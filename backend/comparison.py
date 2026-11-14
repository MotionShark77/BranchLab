"""Comparative benchmark of the five BranchLab predictors (software only).

Every predictor receives the SAME branch sequence for each workload, is built
fresh (documented initial state) before each run, and is asked for its
prediction BEFORE it sees the actual outcome. Counting is done here, not by the
hardware experiment runner, so the two code paths act as independent checks.

IMPORTANT: every number produced here is a SOFTWARE SIMULATION. The
``three_bit_fsm`` row is the Python reference model of the hardware FSM, not a
measurement of the physical IC circuit (which has not been validated).
Physical measurements belong in hardware/results.json and are never mixed in.

Usage (from the project root):

    python -m backend.comparison                       # run everything, print table
    python -m backend.comparison --workload loop       # one workload
    python -m backend.comparison --predictor adaptive  # one predictor
    python -m backend.comparison --export --plots      # write CSV, JSON, PNG
"""

import argparse
import csv
import json
import time
from datetime import datetime
from pathlib import Path

from backend.workloads import (
    alternating_workload,
    always_not_taken_workload,
    always_taken_workload,
    loop_workload,
    mostly_not_taken_workload,
    mostly_taken_workload,
    random_workload,
    repeating_pattern_workload,
)
from hardware.software_model import make_predictor

FINAL_PREDICTORS = (
    "perceptron",
    "adaptive",
    "hysteresis",
    "meta_perceptron",
    "three_bit_fsm",
)
LEGACY_PREDICTORS = ("two_bit",)

DISPLAY_NAMES = {
    "perceptron": "Perceptron",
    "adaptive": "Adaptive",
    "hysteresis": "Hysteresis",
    "meta_perceptron": "Meta-Perceptron",
    "three_bit_fsm": "Three-bit FSM (software model)",
    "two_bit": "Two-bit (legacy, software)",
}

SOURCE = "software_simulation"
SOURCE_NOTES = {
    "three_bit_fsm": (
        "Python reference model of the hardware FSM. NOT a measurement of the "
        "physical IC circuit."
    ),
}

DEFAULT_LENGTH = 200
DEFAULT_SEED = 12345

WORKLOAD_DESCRIPTIONS = {
    "always_taken": "Every branch Taken.",
    "always_not_taken": "Every branch Not Taken.",
    "alternating": "T/N alternating, starting Not Taken (0,1,0,1,...).",
    "mostly_taken": "Taken except the final branch (mirror of mostly_not_taken).",
    "mostly_not_taken": "Not Taken except the final branch.",
    "loop": "Loop branch: 7 Taken then 1 Not Taken, repeated.",
    "random": "Fair-coin random outcomes from a fixed seed.",
    "biased_random": "90% Taken random outcomes from a fixed seed.",
    "repeating_mixed": "Repeating pattern T,T,N,T,N,N.",
}


def build_workloads(length=DEFAULT_LENGTH, seed=DEFAULT_SEED):
    """Return {name: trace}; every trace has exactly ``length`` outcomes."""
    if not isinstance(length, int) or isinstance(length, bool) or length < 8:
        raise ValueError("Length must be an integer >= 8.")

    loop_body = loop_workload(8)
    loop = (loop_body * (length // len(loop_body) + 1))[:length]

    return {
        "always_taken": always_taken_workload(length),
        "always_not_taken": always_not_taken_workload(length),
        "alternating": alternating_workload(length),
        "mostly_taken": mostly_taken_workload(length),
        "mostly_not_taken": mostly_not_taken_workload(length),
        "loop": loop,
        "random": random_workload(length, seed, 0.5),
        "biased_random": random_workload(length, seed + 1, 0.9),
        "repeating_mixed": repeating_pattern_workload(length),
    }


def evaluate(predictor_name, trace, timing=True, timing_repeats=5):
    """Run one predictor over one trace and count its results.

    A brand-new predictor is built for every run, the prediction is read
    before ``update``, and nothing but the actual outcome is passed in.
    """
    trace = list(trace)
    predictor = make_predictor(predictor_name)
    predictions = []
    correct = 0

    for actual in trace:
        prediction = predictor.prediction  # BEFORE update
        predictions.append(prediction)
        correct += int(prediction == actual)
        predictor.update(actual)

    total = len(trace)
    incorrect = total - correct

    row = {
        "predictor": predictor_name,
        "predictor_label": DISPLAY_NAMES.get(predictor_name, predictor_name),
        "total_branches": total,
        "correct_predictions": correct,
        "incorrect_predictions": incorrect,
        "accuracy_percent": 100.0 * correct / total if total else 0.0,
        "misprediction_percent": 100.0 * incorrect / total if total else 0.0,
        "source": SOURCE,
        "source_note": SOURCE_NOTES.get(predictor_name, ""),
        "predictions": "".join(str(p) for p in predictions),
    }

    if timing:
        best = None
        for _ in range(timing_repeats):
            fresh = make_predictor(predictor_name)
            start = time.perf_counter()
            for actual in trace:
                fresh.prediction
                fresh.update(actual)
            elapsed = time.perf_counter() - start
            best = elapsed if best is None else min(best, elapsed)
        row["execution_time_ms"] = best * 1000.0

    return row


def run_comparison(
    predictors=FINAL_PREDICTORS,
    workloads=None,
    length=DEFAULT_LENGTH,
    seed=DEFAULT_SEED,
    timing=True,
):
    """Run every selected predictor on every selected workload.

    Returns a dict with ``rows`` (one per predictor x workload), the exact
    ``workloads`` traces used, and metadata.
    """
    available = build_workloads(length, seed)
    names = list(available) if workloads is None else list(workloads)

    for name in names:
        if name not in available:
            raise ValueError(
                f"Unknown workload {name!r}. Choose from: {', '.join(available)}"
            )

    predictors = list(predictors)
    for name in predictors:
        make_predictor(name)  # raises ValueError for unknown names

    rows = []
    for workload in names:
        trace = available[workload]
        for predictor in predictors:
            row = evaluate(predictor, trace, timing=timing)
            row["workload"] = workload
            rows.append(row)

    return {
        "metadata": {
            "source": SOURCE,
            "notice": (
                "All results are software simulations. The three_bit_fsm rows "
                "come from the Python reference model, not from the physical "
                "IC circuit. No hardware measurements are included."
            ),
            "length": length,
            "seed": seed,
            "predictors": predictors,
            "workloads": names,
            "timing_note": (
                "execution_time_ms is the best of 5 runs of the pure-Python "
                "loop; indicative only and machine dependent."
                if timing else "timing disabled"
            ),
        },
        "workloads": {name: available[name] for name in names},
        "rows": rows,
    }


def overall_summary(results):
    """Pooled accuracy per predictor across all workloads in ``results``."""
    summary = {}
    for row in results["rows"]:
        entry = summary.setdefault(row["predictor"], {"total": 0, "correct": 0})
        entry["total"] += row["total_branches"]
        entry["correct"] += row["correct_predictions"]

    return {
        name: {
            "total_branches": v["total"],
            "correct_predictions": v["correct"],
            "accuracy_percent": 100.0 * v["correct"] / v["total"] if v["total"] else 0.0,
            "misprediction_percent": 100.0 * (v["total"] - v["correct"]) / v["total"]
            if v["total"] else 0.0,
        }
        for name, v in summary.items()
    }


CSV_FIELDS = [
    "predictor", "workload", "total_branches", "correct_predictions",
    "incorrect_predictions", "accuracy_percent", "misprediction_percent",
    "source", "source_note", "execution_time_ms",
]


def make_run_directory(base="results/comparison", now=None):
    """Create a new timestamped directory; never reuses an existing one."""
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    base = Path(base)
    path = base / f"run_{stamp}"
    counter = 1
    while path.exists():
        counter += 1
        path = base / f"run_{stamp}_{counter}"
    path.mkdir(parents=True)
    return path


def _refuse_overwrite(path):
    if Path(path).exists():
        raise FileExistsError(f"Refusing to overwrite existing results file: {path}")


def export_csv(results, path):
    path = Path(path)
    _refuse_overwrite(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in results["rows"]:
            writer.writerow({k: row.get(k, "") for k in CSV_FIELDS})

    return path


def export_json(results, path):
    """Write rows plus raw data (exact traces and per-branch predictions)."""
    path = Path(path)
    _refuse_overwrite(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "metadata": {
            **results["metadata"],
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        },
        "overall": overall_summary(results),
        "workloads": {k: "".join(map(str, v)) for k, v in results["workloads"].items()},
        "rows": results["rows"],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def print_table(results):
    print("\nBRANCHLAB: FIVE-PREDICTOR COMPARISON (SOFTWARE SIMULATION)")
    print(f"length={results['metadata']['length']}  seed={results['metadata']['seed']}")
    print("three_bit_fsm = Python reference model, not a hardware measurement.")
    print("=" * 84)
    print(f"{'Workload':<18}{'Predictor':<32}{'Correct':>9}{'Wrong':>7}{'Acc %':>8}{'Miss %':>8}")
    print("-" * 84)
    for row in results["rows"]:
        print(
            f"{row['workload']:<18}{row['predictor_label']:<32}"
            f"{row['correct_predictions']:>9}{row['incorrect_predictions']:>7}"
            f"{row['accuracy_percent']:>8.2f}{row['misprediction_percent']:>8.2f}"
        )
    print("=" * 84)
    print("Overall (pooled over the selected workloads):")
    for name, entry in overall_summary(results).items():
        print(f"  {DISPLAY_NAMES.get(name, name):<32}{entry['accuracy_percent']:>7.2f}%")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Compare the five BranchLab predictors (software simulation)."
    )
    parser.add_argument("--workload", action="append", help="Run only this workload (repeatable).")
    parser.add_argument("--predictor", action="append", help="Run only this predictor (repeatable).")
    parser.add_argument("--include-legacy", action="store_true", help="Also run the legacy two_bit predictor.")
    parser.add_argument("--length", type=int, default=DEFAULT_LENGTH)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--no-timing", action="store_true", help="Skip execution-time measurement.")
    parser.add_argument("--export", action="store_true", help="Write CSV and JSON.")
    parser.add_argument("--plots", action="store_true", help="Write PNG charts.")
    parser.add_argument("--output-dir", help="Existing or new directory for exports (default: new results/comparison/run_<timestamp>).")
    parser.add_argument("--list", action="store_true", help="List predictors and workloads and exit.")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    if args.list:
        print("Predictors:", ", ".join(FINAL_PREDICTORS + LEGACY_PREDICTORS))
        for name, text in WORKLOAD_DESCRIPTIONS.items():
            print(f"  {name:<18}{text}")
        return None

    predictors = args.predictor or list(FINAL_PREDICTORS)
    if args.include_legacy and not args.predictor:
        predictors += list(LEGACY_PREDICTORS)

    try:
        results = run_comparison(
            predictors, args.workload, args.length, args.seed, timing=not args.no_timing
        )
    except ValueError as error:
        raise SystemExit(f"error: {error}")

    print_table(results)

    if args.export or args.plots:
        directory = Path(args.output_dir) if args.output_dir else make_run_directory()
        directory.mkdir(parents=True, exist_ok=True)

        if args.export:
            print("CSV :", export_csv(results, directory / "comparison_results.csv"))
            print("JSON:", export_json(results, directory / "comparison_results.json"))

        if args.plots:
            from backend.plots import save_all_plots

            for path in save_all_plots(results, directory):
                print("PNG :", path)

    return results


if __name__ == "__main__":
    main()
