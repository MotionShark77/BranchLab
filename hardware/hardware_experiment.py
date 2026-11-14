"""Run a branch workload on the Arduino and compare it with the software model.

Each branch is shown on the LEDs: the prediction first, then the actual
outcome (and the red miss LED if the prediction was wrong). ``--delay`` sets
the time per branch so the LEDs are readable.

Examples (run from the project root):

    python -m hardware.hardware_experiment --list-ports
    python -m hardware.hardware_experiment --port COM3 --workload loop --delay 0.6
    python -m hardware.hardware_experiment --simulate --workload alternating
"""

import argparse
import json
import time
from pathlib import Path

from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)
from hardware.software_model import (
    PREDICTOR_NAMES,
    make_predictor,
    observable_state,
)

WORKLOADS = {
    "loop": loop_workload,
    "alternating": alternating_workload,
    "mostly_not_taken": mostly_not_taken_workload,
    # --length is the inner-loop length; the outer loop runs 3 times.
    "nested_loop": lambda length: nested_loop_workload(3, length),
}


def build_trace(workload, length=20, repeat=1):
    if workload not in WORKLOADS:
        raise ValueError(
            f"Unknown workload {workload!r}. Choose from: {', '.join(WORKLOADS)}"
        )

    if length < 1:
        raise ValueError("length must be at least 1")

    if repeat < 1:
        raise ValueError("repeat must be at least 1")

    return WORKLOADS[workload](length) * repeat


def run_experiment(client, outcomes, predictor="two_bit", delay=0.0, sleep=time.sleep):
    """Send every outcome to ``client`` and compare it with the software model.

    ``delay`` is the total time per branch in seconds. Half is spent with only
    the prediction shown, half with the result shown.
    """
    outcomes = list(outcomes)
    reference = make_predictor(predictor)

    client.reset(predictor)

    errors = 0
    software_errors = 0
    mismatches = 0
    records = []

    for index, actual in enumerate(outcomes):
        result = client.predict()
        prediction = result["prediction"]

        software_prediction = reference.prediction
        software_state_before = observable_state(reference)

        if delay > 0:
            sleep(delay / 2)  # prediction LED visible, result LEDs dark

        update = client.update(actual)

        reference.update(actual)
        software_state_after = observable_state(reference)

        if delay > 0:
            sleep(delay / 2)  # actual / miss LEDs visible

        correct = prediction == actual
        errors += int(not correct)
        software_errors += int(software_prediction != actual)

        matches_software = (
            prediction == software_prediction
            and result["state"] == software_state_before
            and update["state"] == software_state_after
        )
        mismatches += int(not matches_software)

        records.append({
            "index": index,
            "prediction": prediction,
            "actual": actual,
            "correct": correct,
            "state_before_update": result["state"],
            "state_after_update": update["state"],
            "software_prediction": software_prediction,
            "software_state_before_update": software_state_before,
            "software_state_after_update": software_state_after,
            "matches_software": matches_software,
        })

    total = len(outcomes)

    return {
        "predictor": predictor,
        "total_predictions": total,
        "errors": errors,
        "accuracy_percent": 100.0 * (total - errors) / total if total else 0.0,
        "software_errors": software_errors,
        "software_accuracy_percent": (
            100.0 * (total - software_errors) / total if total else 0.0
        ),
        "mismatches_vs_software": mismatches,
        "records": records,
    }


def run_phase6a_experiment(client, outcomes, delay=0.0, sleep=time.sleep):
    """Run the five-predictor Phase 6A experiment.

    ``client`` must be open (ping-able) and will be reset to THREE_BIT_FSM mode
    internally.  The four software predictors are created fresh inside this
    function.  ``delay`` is seconds per branch; half shown before UPDATE, half
    after.

    Returns a dict with per-branch records and aggregate accuracy statistics.
    The FSM prediction comes from the physical circuit (via client.leds());
    software predictions are computed by the Python reference models.
    """
    from hardware.software_model import make_predictor

    outcomes = list(outcomes)

    pred_perceptron = make_predictor("perceptron")
    pred_adaptive   = make_predictor("adaptive")
    pred_hysteresis = make_predictor("hysteresis")
    pred_meta       = make_predictor("meta_perceptron")

    client.reset("three_bit_fsm")

    errors = {
        "perceptron":    0,
        "adaptive":      0,
        "hysteresis":    0,
        "meta_perceptron": 0,
        "fsm":           0,
    }
    records = []

    for index, actual in enumerate(outcomes):
        # Prediction phase: read all five predictions before any update.
        p_perc = pred_perceptron.prediction
        p_adap = pred_adaptive.prediction
        p_hyst = pred_hysteresis.prediction
        p_meta = pred_meta.prediction

        # Send software predictions to Arduino; Arduino reads t2 and lights LEDs.
        leds_result = client.leds(p_perc, p_adap, p_hyst, p_meta)
        p_fsm      = leds_result["fsm_pred"]
        fsm_before = leds_result["fsm_state"]

        if delay > 0:
            sleep(delay / 2)

        # Update phase: clock the physical FSM.
        update_result = client.update(actual)
        fsm_after = update_result["state"]

        if delay > 0:
            sleep(delay / 2)

        # Update all four software predictors after their predictions are recorded.
        pred_perceptron.update(actual)
        pred_adaptive.update(actual)
        pred_hysteresis.update(actual)
        pred_meta.update(actual)

        # Accumulate per-predictor errors.
        for name, pred in (
            ("perceptron",     p_perc),
            ("adaptive",       p_adap),
            ("hysteresis",     p_hyst),
            ("meta_perceptron", p_meta),
            ("fsm",            p_fsm),
        ):
            if pred != actual:
                errors[name] += 1

        records.append({
            "index":            index,
            "actual":           actual,
            "perceptron":       p_perc,
            "adaptive":         p_adap,
            "hysteresis":       p_hyst,
            "meta_perceptron":  p_meta,
            "fsm_prediction":   p_fsm,
            "fsm_state_before": fsm_before,
            "fsm_state_after":  fsm_after,
        })

    total = len(outcomes)
    accuracy = {
        name: 100.0 * (total - err) / total if total else 0.0
        for name, err in errors.items()
    }

    return {
        "mode":     "phase6a",
        "total":    total,
        "errors":   errors,
        "accuracy": accuracy,
        "records":  records,
    }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Run a BranchLab experiment on an Arduino Uno with LEDs."
    )
    parser.add_argument("--port", help="Serial port, e.g. COM3 or /dev/cu.usbmodemXXXX")
    parser.add_argument("--list-ports", action="store_true", help="List serial ports and exit")
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use the software model instead of an Arduino (no hardware needed)",
    )
    parser.add_argument("--predictor", choices=PREDICTOR_NAMES, default="two_bit")
    parser.add_argument("--workload", choices=sorted(WORKLOADS), default="alternating")
    parser.add_argument("--length", type=int, default=20)
    parser.add_argument("--repeat", type=int, default=1, help="Repeat the workload N times")
    parser.add_argument(
        "--delay",
        type=float,
        default=0.6,
        help="Seconds per branch so the LEDs are readable (0 = full speed)",
    )
    parser.add_argument("--output", default="hardware/results.json")

    args = parser.parse_args(argv)

    if args.delay < 0:
        parser.error("--delay must not be negative")

    if not args.list_ports and not args.simulate and not args.port:
        parser.error("--port is required unless --simulate or --list-ports is used")

    return args


def main(argv=None):
    args = parse_args(argv)

    if args.list_ports:
        from hardware.serial_client import BranchLabSerialClient

        for port in BranchLabSerialClient.list_ports():
            print(f"{port['device']}  {port['description']}")
        return

    try:
        outcomes = build_trace(args.workload, args.length, args.repeat)
    except ValueError as error:
        raise SystemExit(f"error: {error}")

    if args.simulate:
        from hardware.software_model import SoftwareModelClient

        client = SoftwareModelClient()
    else:
        from hardware.serial_client import PREDICTORS, BranchLabSerialClient

        if args.predictor not in PREDICTORS:
            raise SystemExit(
                f"error: predictor {args.predictor!r} is a Python reference "
                "model only and is not available on the Arduino yet."
            )

        client = BranchLabSerialClient(args.port)

    with client:
        print(client.ping())
        result = run_experiment(client, outcomes, args.predictor, args.delay)

    summary = {key: value for key, value in result.items() if key != "records"}
    print(json.dumps(summary, indent=2))

    if args.simulate:
        result["source"] = "software reference model (not a hardware measurement)"

    result["workload"] = args.workload
    result["length"] = args.length
    result["repeat"] = args.repeat

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")

    print(f"Detailed results saved to {output}")


if __name__ == "__main__":
    main()
