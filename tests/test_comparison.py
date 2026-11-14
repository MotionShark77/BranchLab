"""Phase 5: comparative benchmark, export, plots (software simulation only)."""
import csv
import json
from pathlib import Path

import pytest

import backend.comparison as comparison
from backend.comparison import (
    FINAL_PREDICTORS,
    build_workloads,
    evaluate,
    export_csv,
    export_json,
    make_run_directory,
    main,
    overall_summary,
    run_comparison,
)
from backend.workloads import (
    always_not_taken_workload,
    always_taken_workload,
    mostly_taken_workload,
    random_workload,
    repeating_pattern_workload,
)
from hardware.hardware_experiment import run_experiment
from hardware.software_model import SoftwareModelClient, make_predictor

LENGTH = 60


@pytest.fixture(scope="module")
def results():
    return run_comparison(length=LENGTH, timing=False)


# ---------- workloads ----------
def test_all_requested_workloads_present():
    names = set(build_workloads(LENGTH))
    assert {"always_taken", "always_not_taken", "alternating", "mostly_taken",
            "mostly_not_taken", "loop", "random", "repeating_mixed"} <= names


def test_workloads_have_requested_length_and_binary_values():
    for name, trace in build_workloads(LENGTH).items():
        assert len(trace) == LENGTH, name
        assert set(trace) <= {0, 1}, name


def test_new_generators_basic_shapes():
    assert always_taken_workload(5) == [1] * 5
    assert always_not_taken_workload(5) == [0] * 5
    assert mostly_taken_workload(5) == [1, 1, 1, 1, 0]
    assert repeating_pattern_workload(7, (1, 0, 0)) == [1, 0, 0, 1, 0, 0, 1]


@pytest.mark.parametrize("call", [
    lambda: always_taken_workload(0), lambda: random_workload(5, seed="x"),
    lambda: random_workload(5, 0, 1.5), lambda: repeating_pattern_workload(5, ()),
    lambda: repeating_pattern_workload(5, (1, 2)), lambda: build_workloads(3),
])
def test_workload_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()


def test_seeded_random_reproducible_and_seed_sensitive():
    assert random_workload(100, 7) == random_workload(100, 7)
    assert random_workload(100, 7) != random_workload(100, 8)
    assert build_workloads(LENGTH, 5)["random"] == build_workloads(LENGTH, 5)["random"]


def test_random_workload_does_not_touch_global_rng():
    import random
    random.seed(99)
    expected = random.random()
    random.seed(99)
    random_workload(50, 1)
    assert random.random() == expected


# ---------- fairness ----------
def test_identical_trace_delivered_to_every_predictor(monkeypatch):
    seen = {}
    real = comparison.make_predictor

    def spy(name):
        predictor = real(name)
        log = seen.setdefault(name, [])
        original = predictor.update

        def update(actual):
            log.append(actual)
            return original(actual)

        predictor.update = update
        return predictor

    monkeypatch.setattr(comparison, "make_predictor", spy)
    run_comparison(workloads=["loop"], length=LENGTH, timing=False)
    expected = build_workloads(LENGTH)["loop"]
    assert set(seen) == set(FINAL_PREDICTORS)
    for name, delivered in seen.items():
        assert delivered == expected, name


def test_fresh_predictor_for_every_run(monkeypatch):
    built = []
    real = comparison.make_predictor
    monkeypatch.setattr(comparison, "make_predictor",
                        lambda n: built.append(n) or real(n))
    run_comparison(workloads=["loop", "alternating"], length=LENGTH, timing=False)
    # one construction per (workload, predictor) plus one validation per predictor
    assert len(built) == 2 * len(FINAL_PREDICTORS) + len(FINAL_PREDICTORS)


def test_results_independent_of_run_order():
    a = run_comparison(workloads=["alternating", "loop"], length=LENGTH, timing=False)
    b = run_comparison(workloads=["loop", "alternating"], length=LENGTH, timing=False)
    key = lambda r: (r["workload"], r["predictor"])
    assert {key(r): r["predictions"] for r in a["rows"]} == \
           {key(r): r["predictions"] for r in b["rows"]}


def test_prediction_before_update_ordering():
    log = []

    class Probe:
        @property
        def prediction(self):
            log.append("predict")
            return 1

        def update(self, actual):
            log.append("update")

    original = comparison.make_predictor
    comparison.make_predictor = lambda name: Probe()
    try:
        evaluate("perceptron", [1, 0, 1], timing=False)
    finally:
        comparison.make_predictor = original
    assert log == ["predict", "update"] * 3


def test_outcome_not_leaked_into_prediction():
    """Prediction at step i must not depend on outcome i: flip it and compare."""
    for name in FINAL_PREDICTORS:
        base = [1, 0, 1, 1, 0, 0, 1, 0]
        for i in range(len(base)):
            flipped = base[:]
            flipped[i] ^= 1
            a = evaluate(name, base, timing=False)["predictions"]
            b = evaluate(name, flipped, timing=False)["predictions"]
            assert a[: i + 1] == b[: i + 1], (name, i)


def test_meta_perceptron_uses_own_internal_bases():
    p = make_predictor("meta_perceptron")
    assert p.perceptron is not make_predictor("meta_perceptron").perceptron
    row = evaluate("meta_perceptron", build_workloads(LENGTH)["loop"], timing=False)
    again = evaluate("meta_perceptron", build_workloads(LENGTH)["loop"], timing=False)
    assert row["predictions"] == again["predictions"]


def test_reset_between_experiments_same_predictor_name():
    trace = build_workloads(LENGTH)["alternating"]
    first = evaluate("adaptive", trace, timing=False)
    evaluate("adaptive", build_workloads(LENGTH)["always_taken"], timing=False)
    assert evaluate("adaptive", trace, timing=False)["predictions"] == first["predictions"]


# ---------- calculations ----------
def test_accuracy_and_misprediction_arithmetic(results):
    for row in results["rows"]:
        assert row["correct_predictions"] + row["incorrect_predictions"] == row["total_branches"]
        assert row["accuracy_percent"] == pytest.approx(
            100 * row["correct_predictions"] / row["total_branches"])
        assert row["accuracy_percent"] + row["misprediction_percent"] == pytest.approx(100)


def test_counts_match_independent_recount(results):
    traces = results["workloads"]
    for row in results["rows"]:
        actual = traces[row["workload"]]
        predicted = [int(c) for c in row["predictions"]]
        assert len(predicted) == len(actual)
        wrong = sum(p != a for p, a in zip(predicted, actual))
        assert row["incorrect_predictions"] == wrong


def test_known_hand_computed_values():
    # three_bit_fsm from 100 on all-taken: predicts N,T,T,... -> 1 miss in 10
    r = evaluate("three_bit_fsm", [1] * 10, timing=False)
    assert (r["correct_predictions"], r["incorrect_predictions"]) == (9, 1)
    # hysteresis on alternating 0,1,0,1: always predicts N -> half right
    r = evaluate("hysteresis", [0, 1] * 5, timing=False)
    assert r["accuracy_percent"] == 50.0
    # hysteresis on all taken: 2 misses before flip
    r = evaluate("hysteresis", [1] * 10, timing=False)
    assert r["incorrect_predictions"] == 2


def test_agrees_with_existing_experiment_runner(results):
    traces = results["workloads"]
    for row in results["rows"]:
        run = run_experiment(SoftwareModelClient(), traces[row["workload"]], row["predictor"])
        assert run["errors"] == row["incorrect_predictions"]


def test_empty_trace_is_safe():
    r = evaluate("perceptron", [], timing=False)
    assert r["total_branches"] == 0 and r["accuracy_percent"] == 0.0


def test_overall_summary_pooled(results):
    summary = overall_summary(results)
    assert set(summary) == set(FINAL_PREDICTORS)
    name = "adaptive"
    rows = [r for r in results["rows"] if r["predictor"] == name]
    assert summary[name]["correct_predictions"] == sum(r["correct_predictions"] for r in rows)


def test_reproducible_runs(results):
    again = run_comparison(length=LENGTH, timing=False)
    assert again["rows"] == results["rows"]


def test_selection_and_unknown_names():
    r = run_comparison(predictors=["adaptive"], workloads=["loop"], length=LENGTH, timing=False)
    assert len(r["rows"]) == 1
    with pytest.raises(ValueError):
        run_comparison(workloads=["nope"], length=LENGTH)
    with pytest.raises(ValueError):
        run_comparison(predictors=["nope"], length=LENGTH)


def test_default_is_exactly_the_five_final_predictors(results):
    assert results["metadata"]["predictors"] == list(FINAL_PREDICTORS)
    assert "two_bit" not in {r["predictor"] for r in results["rows"]}


def test_timing_recorded_when_enabled():
    r = run_comparison(predictors=["adaptive"], workloads=["loop"], length=LENGTH, timing=True)
    assert r["rows"][0]["execution_time_ms"] >= 0


# ---------- export ----------
def test_csv_export(results, tmp_path):
    path = export_csv(results, tmp_path / "r.csv")
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(results["rows"])
    for needed in ("predictor", "workload", "total_branches", "correct_predictions",
                   "incorrect_predictions", "accuracy_percent", "misprediction_percent"):
        assert needed in rows[0]
    first = results["rows"][0]
    assert rows[0]["predictor"] == first["predictor"]
    assert float(rows[0]["accuracy_percent"]) == pytest.approx(first["accuracy_percent"])


def test_json_export_has_rows_and_raw_data(results, tmp_path):
    path = export_json(results, tmp_path / "r.json")
    data = json.loads(path.read_text())
    assert len(data["rows"]) == len(results["rows"])
    assert data["metadata"]["seed"] == results["metadata"]["seed"]
    # raw traces preserved exactly
    for name, trace in results["workloads"].items():
        assert data["workloads"][name] == "".join(map(str, trace))
    assert "overall" in data
    assert all("predictions" in r for r in data["rows"])


def test_export_never_overwrites(results, tmp_path):
    export_csv(results, tmp_path / "r.csv")
    with pytest.raises(FileExistsError):
        export_csv(results, tmp_path / "r.csv")
    export_json(results, tmp_path / "r.json")
    with pytest.raises(FileExistsError):
        export_json(results, tmp_path / "r.json")


def test_run_directories_are_unique(tmp_path):
    from datetime import datetime
    now = datetime(2026, 1, 1, 12, 0, 0)
    a = make_run_directory(tmp_path, now)
    b = make_run_directory(tmp_path, now)
    assert a != b and a.exists() and b.exists()


# ---------- simulated vs physical separation ----------
def test_every_row_is_labelled_software_simulation(results):
    for row in results["rows"]:
        assert row["source"] == "software_simulation"
    fsm = [r for r in results["rows"] if r["predictor"] == "three_bit_fsm"]
    assert fsm and all("not a measurement" in r["source_note"].lower() for r in fsm)
    assert all("software model" in r["predictor_label"].lower() for r in fsm)


def test_exports_state_simulation_and_contain_no_hardware_fields(results, tmp_path):
    data = json.loads(export_json(results, tmp_path / "r.json").read_text())
    assert data["metadata"]["source"] == "software_simulation"
    assert "no hardware measurements" in data["metadata"]["notice"].lower()
    assert not any("hardware_result" in k or "measured" in k for k in data["rows"][0])


def test_comparison_never_touches_hardware_results_file(tmp_path):
    hw = Path("hardware/results.json")
    before = hw.read_bytes() if hw.exists() else None
    main(["--no-timing", "--length", "20", "--export", "--output-dir", str(tmp_path / "o")])
    assert (hw.read_bytes() if hw.exists() else None) == before
    assert (tmp_path / "o" / "comparison_results.csv").exists()


def test_comparison_module_does_not_use_serial_client():
    import inspect
    assert "serial_client" not in inspect.getsource(comparison)


# ---------- plots ----------
def test_plot_files_generated(results, tmp_path):
    from backend.plots import save_all_plots
    paths = save_all_plots(results, tmp_path)
    assert {p.name for p in paths} == {
        "overall_accuracy.png", "accuracy_by_workload.png",
        "misprediction_rate_by_workload.png", "workload_panels.png"}
    for p in paths:
        assert p.exists() and p.stat().st_size > 5000
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


# ---------- CLI ----------
def test_cli_single_workload_and_predictor(tmp_path, capsys):
    r = main(["--workload", "loop", "--predictor", "meta_perceptron", "--no-timing", "--length", "40"])
    assert [(x["workload"], x["predictor"]) for x in r["rows"]] == [("loop", "meta_perceptron")]
    assert "software simulation" in capsys.readouterr().out.lower()


def test_cli_export_and_plots(tmp_path):
    main(["--no-timing", "--length", "30", "--export", "--plots", "--output-dir", str(tmp_path)])
    names = {p.name for p in tmp_path.iterdir()}
    assert {"comparison_results.csv", "comparison_results.json", "overall_accuracy.png"} <= names


def test_cli_include_legacy_and_list(capsys):
    r = main(["--include-legacy", "--no-timing", "--length", "20", "--workload", "loop"])
    assert "two_bit" in {x["predictor"] for x in r["rows"]}
    main(["--list"])
    assert "random" in capsys.readouterr().out


def test_cli_rejects_unknown_workload():
    with pytest.raises(SystemExit):
        main(["--workload", "nope"])
