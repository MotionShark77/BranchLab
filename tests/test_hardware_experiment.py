import pytest

from backend.simulator import BranchSimulator
from backend.workloads import alternating_workload, loop_workload
from hardware.hardware_experiment import build_trace, run_experiment, parse_args
from hardware.software_model import SoftwareModelClient


def test_build_trace_matches_backend_workloads():
    assert build_trace("loop", 8) == loop_workload(8)
    assert build_trace("alternating", 20) == alternating_workload(20)


def test_build_trace_repeat():
    assert build_trace("loop", 4, repeat=3) == loop_workload(4) * 3


@pytest.mark.parametrize(
    ("workload", "length", "repeat"),
    [("nope", 5, 1), ("loop", 0, 1), ("loop", 5, 0)],
)
def test_build_trace_rejects_bad_input(workload, length, repeat):
    with pytest.raises(ValueError):
        build_trace(workload, length, repeat)


@pytest.mark.parametrize("predictor", ["two_bit", "perceptron"])
@pytest.mark.parametrize("workload", ["loop", "alternating", "mostly_not_taken", "nested_loop"])
def test_software_model_matches_reference_exactly(predictor, workload):
    trace = build_trace(workload, 12, repeat=2)

    result = run_experiment(SoftwareModelClient(), trace, predictor)

    assert result["mismatches_vs_software"] == 0
    assert result["errors"] == result["software_errors"]
    assert result["total_predictions"] == len(trace)


def test_two_bit_accuracy_matches_branch_simulator():
    trace = build_trace("alternating", 20)

    result = run_experiment(SoftwareModelClient(), trace, "two_bit")
    simulated = BranchSimulator().run(trace)

    assert result["accuracy_percent"] == pytest.approx(simulated["accuracy"])
    assert result["errors"] == simulated["mispredictions"]


def test_delay_is_split_between_prediction_and_result():
    sleeps = []

    run_experiment(
        SoftwareModelClient(),
        [1, 0, 1],
        "two_bit",
        delay=0.6,
        sleep=sleeps.append,
    )

    assert sleeps == [pytest.approx(0.3)] * 6


def test_no_sleep_without_delay():
    sleeps = []

    run_experiment(SoftwareModelClient(), [1, 0], "two_bit", delay=0, sleep=sleeps.append)

    assert sleeps == []


class FlippedPredictionClient(SoftwareModelClient):
    """A faulty 'hardware' that inverts its prediction."""

    def predict(self):
        result = super().predict()
        result["prediction"] ^= 1
        return result


def test_mismatch_with_software_is_detected():
    result = run_experiment(FlippedPredictionClient(), [1, 1, 0, 0], "two_bit")

    assert result["mismatches_vs_software"] == 4
    assert all(not record["matches_software"] for record in result["records"])


def test_unknown_predictor_is_rejected():
    with pytest.raises(ValueError):
        run_experiment(SoftwareModelClient(), [1], "no_such_predictor")


def test_port_required_unless_simulating():
    with pytest.raises(SystemExit):
        parse_args(["--workload", "loop"])

    assert parse_args(["--simulate"]).simulate is True
    assert parse_args(["--port", "COM3"]).port == "COM3"


# --- ThreeBitFSM integration (Python reference model, not hardware) ---

from backend.predictors import TwoBitPredictor
from backend.three_bit_fsm import ThreeBitFSM
from hardware.hardware_experiment import main as experiment_main
from hardware.software_model import make_predictor, observable_state

FSM_SPEC = [  # (actual, state after update) from reset 100
    (1, (1, 1, 0)), (1, (1, 1, 1)), (1, (1, 1, 1)),
    (0, (1, 1, 0)), (0, (1, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0)),
]


def test_three_bit_fsm_selectable_via_make_predictor():
    model = make_predictor("three_bit_fsm")
    assert isinstance(model, ThreeBitFSM)
    assert make_predictor("THREE_BIT_FSM").get_state() == (1, 0, 0)


def test_other_predictors_still_selectable():
    assert isinstance(make_predictor("two_bit"), TwoBitPredictor)
    assert make_predictor("perceptron").prediction in (0, 1)


def test_fsm_initial_prediction_not_taken_through_client():
    client = SoftwareModelClient()
    client.reset("three_bit_fsm")
    result = client.predict()
    assert result["prediction"] == 0
    assert result["state"] == 0b100
    assert client.model.get_state() == (1, 0, 0)


def test_fsm_transitions_through_client():
    client = SoftwareModelClient()
    client.reset("three_bit_fsm")
    for actual, expected in FSM_SPEC:
        client.predict()
        update = client.update(actual)
        assert client.model.get_state() == expected
        assert update["state"] == int("".join(map(str, expected)), 2)


def test_prediction_is_t2_before_update():
    client = SoftwareModelClient()
    client.reset("three_bit_fsm")
    # Branch 1: state 100 -> predicts 0 although actual is 1; update moves to 110.
    assert client.predict()["prediction"] == 0
    client.update(1)
    # Branch 2: state 110 -> t2 = 1.
    assert client.predict()["prediction"] == 1
    assert client.model.t2 == 1


def test_fsm_reset_restores_100_between_experiments():
    client = SoftwareModelClient()
    run_experiment(client, [1, 1, 1, 1], "three_bit_fsm")
    assert client.model.get_state() == (1, 1, 1)

    result = run_experiment(client, [1, 1, 1, 1], "three_bit_fsm")
    first = result["records"][0]
    assert first["state_before_update"] == 0b100
    assert first["prediction"] == 0


def test_fsm_experiment_records_and_accuracy():
    outcomes = [outcome for outcome, _ in FSM_SPEC]
    result = run_experiment(SoftwareModelClient(), outcomes, "three_bit_fsm")

    # Predictions (t2 before each update): 0,1,1,1,1,0,0 vs actual 1,1,1,0,0,0,0.
    assert [r["prediction"] for r in result["records"]] == [0, 1, 1, 1, 1, 0, 0]
    assert result["errors"] == 3
    assert result["accuracy_percent"] == pytest.approx(100.0 * 4 / 7)
    assert result["mismatches_vs_software"] == 0
    assert [r["state_after_update"] for r in result["records"]] == [6, 7, 7, 6, 4, 0, 0]


@pytest.mark.parametrize("workload", ["loop", "alternating", "mostly_not_taken", "nested_loop"])
def test_fsm_workloads_match_reference(workload):
    trace = build_trace(workload, 12, repeat=2)
    result = run_experiment(SoftwareModelClient(), trace, "three_bit_fsm")

    reference = ThreeBitFSM()
    expected_errors = 0
    for actual in trace:
        expected_errors += int(reference.predict() != actual)
        reference.update(actual)

    assert result["errors"] == expected_errors
    assert result["mismatches_vs_software"] == 0


def test_fsm_is_accepted_with_a_serial_port(tmp_path, monkeypatch):
    """Phase 3: the firmware has a THREE_BIT_FSM mode, so --port is allowed.
    A stand-in client replaces the real serial port (no hardware in tests)."""
    import hardware.serial_client as serial_client

    opened = []

    class StandInClient(SoftwareModelClient):
        def __init__(self, port):
            super().__init__()
            opened.append(port)

    monkeypatch.setattr(serial_client, "BranchLabSerialClient", StandInClient)
    out = tmp_path / "r.json"

    experiment_main(["--port", "COM3", "--predictor", "three_bit_fsm",
                     "--workload", "loop", "--delay", "0", "--output", str(out)])

    assert opened == ["COM3"]


def test_predictor_without_firmware_support_is_rejected_with_a_port():
    # Names the serial client does not know must still be refused for --port.
    import hardware.serial_client as serial_client

    assert "three_bit_fsm" in serial_client.PREDICTORS
    assert "adaptive" not in serial_client.PREDICTORS


def test_fsm_simulate_output_is_labelled_as_software(tmp_path):
    out = tmp_path / "r.json"
    experiment_main(["--simulate", "--predictor", "three_bit_fsm",
                     "--workload", "loop", "--delay", "0", "--output", str(out)])
    import json
    assert "not a hardware measurement" in json.loads(out.read_text())["source"]


# ---------------------------------------------------------------------------
# Phase 6A: run_phase6a_experiment
# ---------------------------------------------------------------------------

from hardware.hardware_experiment import run_phase6a_experiment


def test_phase6a_returns_correct_structure():
    outcomes = [1, 0, 1, 0]
    result = run_phase6a_experiment(SoftwareModelClient(), outcomes)

    assert result["mode"] == "phase6a"
    assert result["total"] == 4
    assert set(result["errors"].keys()) == {
        "perceptron", "adaptive", "hysteresis", "meta_perceptron", "fsm"
    }
    assert set(result["accuracy"].keys()) == result["errors"].keys()
    assert len(result["records"]) == 4


def test_phase6a_record_fields():
    result = run_phase6a_experiment(SoftwareModelClient(), [1, 0])

    for record in result["records"]:
        assert set(record.keys()) >= {
            "index", "actual", "perceptron", "adaptive",
            "hysteresis", "meta_perceptron", "fsm_prediction",
            "fsm_state_before", "fsm_state_after",
        }
        assert record["actual"] in (0, 1)
        assert record["perceptron"] in (0, 1)
        assert record["adaptive"] in (0, 1)
        assert record["hysteresis"] in (0, 1)
        assert record["meta_perceptron"] in (0, 1)
        assert record["fsm_prediction"] in (0, 1)


def test_phase6a_predictions_are_read_before_update():
    """FSM prediction must be from t2 BEFORE the actual outcome is applied."""
    client = SoftwareModelClient()
    # FSM initial state 100 -> t2=0 -> predicts NOT TAKEN.
    result = run_phase6a_experiment(client, [1])  # actual=1 (taken)

    assert result["records"][0]["fsm_prediction"] == 0  # predicted before update
    assert result["records"][0]["actual"] == 1


def test_phase6a_accuracy_all_in_range():
    result = run_phase6a_experiment(SoftwareModelClient(), [1] * 20)
    for acc in result["accuracy"].values():
        assert 0.0 <= acc <= 100.0


def test_phase6a_delay_splits():
    sleeps = []
    run_phase6a_experiment(SoftwareModelClient(), [1, 0], delay=0.4, sleep=sleeps.append)
    assert sleeps == [pytest.approx(0.2)] * 4


def test_phase6a_no_sleep_without_delay():
    sleeps = []
    run_phase6a_experiment(SoftwareModelClient(), [1, 0], delay=0, sleep=sleeps.append)
    assert sleeps == []

