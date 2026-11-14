"""Mock tests for the THREE_BIT_FSM firmware mode.

WHAT THESE TESTS ARE: the real sketch is compiled on a PC against
hardware/mock/harness_fsm.cpp, which contains a behavioural STAND-IN for the
external ICs (the next-state equations live in the harness, not the sketch).
The tests check pin directions, call order, clock-pulse count, serial replies
and error handling.

WHAT THEY ARE NOT: electrical verification. They say nothing about the real
netlist, wiring, timing margins, reset behaviour or noise. Nothing here has
been run on physical hardware.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from backend.three_bit_fsm import ThreeBitFSM
from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)
from hardware.hardware_experiment import run_experiment
from hardware.serial_client import BranchLabSerialClient
from hardware.software_model import make_predictor, observable_state

ROOT = Path(__file__).resolve().parent.parent
SKETCH = ROOT / "hardware" / "branchlab_predictor" / "branchlab_predictor.ino"
MOCK = ROOT / "hardware" / "mock"

pytestmark = pytest.mark.skipif(
    shutil.which("g++") is None, reason="g++ is required to build the firmware mock"
)

SPEC_X = [1, 1, 1, 0, 0, 0, 0]
SPEC_STATES = [0b110, 0b111, 0b111, 0b110, 0b100, 0b000, 0b000]
VALID = {"000": 0, "100": 4, "110": 6, "111": 7}


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    out = tmp_path_factory.mktemp("fsm_firmware") / "sketch_fsm"
    subprocess.run(
        [
            "g++", "-O1", "-w",
            "-I", str(MOCK),
            f'-DINO="{SKETCH}"',
            str(MOCK / "harness_fsm.cpp"),
            "-o", str(out),
        ],
        check=True,
    )
    return out


def _kv(items):
    return dict(item.split("=", 1) for item in items)


def run(binary, commands):
    """Return (setup, steps). Lines starting with '@' configure the stand-in
    circuit and produce no step. Each step is (reply, hw) for one command."""
    completed = subprocess.run(
        [str(binary)],
        input="\n".join(commands) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    lines = completed.stdout.splitlines()
    assert lines[0] == "READY,BranchLab,1"

    head, _, ops = lines[1].partition(",ops=")
    setup = {
        "modes": head.split("=", 1)[1],
        "ops": [op for op in ops.split(";") if op],
    }

    body = lines[2:]
    steps = []
    for i in range(0, len(body), 2):
        assert body[i + 1].startswith("HW,")
        steps.append((body[i], _kv(body[i + 1][3:].split(","))))

    return setup, steps


def replies_of(steps):
    return [reply for reply, _ in steps]


# ------------------------------------------------------ 1. pin configuration

def test_pin_modes_after_setup(binary):
    setup, _ = run(binary, ["PING"])
    # D2 X, D3 CLK, D4 RESET_N = OUTPUT(1); D5 t1, D6 t2, D7 t3 = INPUT(0).
    assert setup["modes"] == "111000"


def test_idle_levels_written_before_pins_become_outputs(binary):
    setup, _ = run(binary, ["PING"])
    ops = setup["ops"]

    # RESET_N must be HIGH and CLK LOW before the pins are driven, so neither
    # glitches (reset pulse / spurious clock edge) at power-up.
    assert ops.index("W4=1") < ops.index("M4=1")
    assert ops.index("W3=0") < ops.index("M3=1")
    assert ops.index("W2=0") < ops.index("M2=1")


def test_state_pins_are_never_driven_or_made_outputs(binary):
    setup, _ = run(binary, ["PING"])
    # Start-up: D5..D7 are configured as INPUT (mode 0) and never written.
    state_pin_ops = [op for op in setup["ops"] if op[1] in "567"]
    assert state_pin_ops == ["M5=0", "M6=0", "M7=0"]

    # Whole run (reset, predictions, updates, status, errors, faults): the
    # harness counts every write / OUTPUT-mode change on D5..D7 per command.
    commands = ["RESET,THREE_BIT_FSM"]
    for x in [1, 0, 1, 1, 0, 0]:
        commands += ["PREDICT", f"UPDATE,{x}"]
    commands += ["STATUS", "UPDATE,9", "@SET 010", "PREDICT", "RESET,THREE_BIT_FSM"]
    _, steps = run(binary, commands)

    assert all(hw["drv567"] == "0" for _, hw in steps)


# -------------------------------------------------------------- 2. reset

def test_reset_pulses_reset_n_low_once_without_clocking(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM"])
    reply, hw = steps[0]

    assert reply == "OK,RESET,THREE_BIT_FSM"
    assert hw["rst"] == "1"        # exactly one active-low pulse
    assert hw["RESET_N"] == "1"    # released (inactive) afterwards
    assert hw["clk"] == "0"        # reset must not create a clock edge
    assert hw["CLK"] == "0" and hw["X"] == "0"
    assert hw["state"] == "100"


def test_reset_returns_circuit_to_100_from_any_valid_state(binary):
    for start in VALID:
        _, steps = run(binary, [f"RESET,THREE_BIT_FSM", f"@SET {start}",
                                "RESET,THREE_BIT_FSM", "PREDICT"])
        assert steps[1][0] == "OK,RESET,THREE_BIT_FSM"
        assert steps[2][0] == "PREDICTION,0,STATE,4"


def test_normal_operation_never_pulses_reset(binary):
    commands = ["RESET,THREE_BIT_FSM"]
    for x in SPEC_X:
        commands += ["PREDICT", f"UPDATE,{x}"]
    commands += ["STATUS", "PING"]
    _, steps = run(binary, commands)

    assert all(hw["rst"] == "0" for _, hw in steps[1:])
    assert all(hw["RESET_N"] == "1" for _, hw in steps)


def test_reset_of_other_modes_does_not_touch_circuit(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@SET 111",
                            "RESET,TWO_BIT", "RESET,PERCEPTRON"])
    for _, hw in steps[1:]:
        assert hw["rst"] == "0"
        assert hw["state"] == "111"


# ------------------------------------------------- 3/4. prediction and state

@pytest.mark.parametrize("bits", list(VALID))
def test_prediction_comes_from_t2_and_state_from_all_three_bits(binary, bits):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", f"@SET {bits}", "PREDICT"])
    reply, hw = steps[1]

    assert reply == f"PREDICTION,{bits[1]},STATE,{VALID[bits]}"
    assert hw["clk"] == "0"        # PREDICT never clocks
    assert hw["rst"] == "0"
    assert hw["state"] == bits     # and never changes the circuit


def test_initial_prediction_is_not_taken(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT"])
    assert steps[1][0] == "PREDICTION,0,STATE,4"


# ---------------------------------------------------- 5. exactly one clock

@pytest.mark.parametrize("actual", [0, 1])
def test_one_clock_pulse_per_update_with_x_set_first(binary, actual):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", f"UPDATE,{actual}"])
    hw = steps[2][1]

    assert hw["clk"] == "1"
    assert hw["edgeX"] == str(actual)   # X was already valid at the edge
    assert hw["CLK"] == "0"             # clock returned low


def test_clock_edges_match_update_count(binary):
    commands = ["RESET,THREE_BIT_FSM"]
    for x in [1, 0, 0, 1, 1, 1, 0]:
        commands += ["PREDICT", f"UPDATE,{x}"]
    _, steps = run(binary, commands)

    edges = [int(hw["clk"]) for _, hw in steps]
    assert edges[0] == 0
    assert edges[1::2] == [0] * 7   # PREDICT: none
    assert edges[2::2] == [1] * 7   # UPDATE: exactly one each


# --------------------------------------------- 6. spec sequence & reference

def test_spec_sequence_read_back_from_circuit(binary):
    commands = ["RESET,THREE_BIT_FSM"]
    for x in SPEC_X:
        commands += ["PREDICT", f"UPDATE,{x}"]
    _, steps = run(binary, commands)

    before = 0b100
    for i, (x, after) in enumerate(zip(SPEC_X, SPEC_STATES)):
        predict_reply, _ = steps[1 + 2 * i]
        update_reply, hw = steps[2 + 2 * i]

        assert predict_reply == f"PREDICTION,{(before >> 1) & 1},STATE,{before}"
        assert update_reply.startswith(f"UPDATED,STATE,{after},TOTAL,{i + 1},")
        assert update_reply.endswith(f",ACTUAL,{x},BEFORE,{before}")
        assert hw["state"] == format(after, "03b")
        before = after


TRACES = {
    "loop": loop_workload(8),
    "alternating": alternating_workload(20),
    "mostly_not_taken": mostly_not_taken_workload(20),
    "nested": nested_loop_workload(3, 4),
    "phases": [1] * 20 + [0] * 20 + alternating_workload(20),
}


@pytest.mark.parametrize("name", TRACES)
def test_firmware_with_standin_circuit_matches_python_reference(binary, name):
    trace = TRACES[name]
    commands = ["RESET,THREE_BIT_FSM"]
    for x in trace:
        commands += ["PREDICT", f"UPDATE,{x}"]
    _, steps = run(binary, commands)

    reference = make_predictor("three_bit_fsm")
    errors = 0
    for i, x in enumerate(trace):
        prediction = reference.prediction
        before = observable_state(reference)
        reference.update(x)
        after = observable_state(reference)
        errors += int(prediction != x)

        assert steps[1 + 2 * i][0] == f"PREDICTION,{prediction},STATE,{before}"
        assert steps[2 + 2 * i][0] == (
            f"UPDATED,STATE,{after},TOTAL,{i + 1},ERRORS,{errors},"
            f"ACTUAL,{x},BEFORE,{before}"
        )


def test_state_is_read_from_pins_not_computed(binary):
    """With a dead clock the circuit state does not change, and the firmware
    must report exactly that (a firmware computing its own FSM would not)."""
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@NOCLOCK", "PREDICT", "UPDATE,1"])
    assert steps[2][0].startswith("UPDATED,STATE,4,")   # still 100
    assert steps[2][1]["clk"] == "1"                    # the pulse was sent


# ------------------------------------------------------ 7. serial responses

def test_status_reports_live_state_totals_and_errors(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "UPDATE,1", "STATUS"])
    assert steps[3][0] == "STATUS,Three-Bit FSM (hardware),6,1,1"


def test_led_outputs_in_fsm_mode(binary):
    # Phase 6A: PREDICT and UPDATE do not drive LEDs.
    # LEDs are only driven by the LEDS command. After RESET all pins are 0.
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "UPDATE,1"])
    assert steps[0][1]["leds"] == "00000"   # RESET clears all LEDs
    assert steps[1][1]["leds"] == "00000"   # PREDICT: no LED change
    assert steps[2][1]["leds"] == "00000"   # UPDATE: no LED change


# ------------------------------------- 8/9/10. invalid input and protocol

def test_protocol_errors_match_existing_conventions(binary):
    _, steps = run(binary, [
        "PING", "UPDATE,1", "RESET,THREE_BIT_FSM", "PREDICT", "PREDICT",
        "UPDATE,5", "UPDATE,x", "UPDATE,", "RESET,META", "BOGUS",
    ])
    assert replies_of(steps) == [
        "PONG,BranchLab,1",
        "ERROR,PREDICTION_REQUIRED",
        "OK,RESET,THREE_BIT_FSM",
        "PREDICTION,0,STATE,4",
        "ERROR,UPDATE_REQUIRED",
        "ERROR,INVALID_OUTCOME",
        "ERROR,INVALID_OUTCOME",
        "ERROR,INVALID_OUTCOME",
        "ERROR,UNKNOWN_PREDICTOR",
        "ERROR,UNKNOWN_COMMAND",
    ]


def test_invalid_outcome_does_not_touch_hardware_and_keeps_prediction(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "UPDATE,2",
                            "UPDATE,1"])
    bad_reply, bad_hw = steps[2]

    assert bad_reply == "ERROR,INVALID_OUTCOME"
    assert bad_hw["clk"] == "0" and bad_hw["X"] == "0"
    assert bad_hw["state"] == "100"
    assert steps[3][0].startswith("UPDATED,STATE,6,TOTAL,1,")  # still usable


def test_update_without_predict_does_not_clock(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "UPDATE,1"])
    assert steps[1][0] == "ERROR,PREDICTION_REQUIRED"
    assert steps[1][1]["clk"] == "0"


@pytest.mark.parametrize("mode,python_name", [("TWO_BIT", "two_bit"),
                                              ("PERCEPTRON", "perceptron")])
def test_existing_modes_unchanged_and_leave_circuit_alone(binary, mode, python_name):
    trace = TRACES["phases"] + loop_workload(5) * 10
    commands = [f"RESET,{mode}"]
    for x in trace:
        commands += ["PREDICT", f"UPDATE,{x}"]
    _, steps = run(binary, commands)

    assert steps[0][0] == f"OK,RESET,{mode}"
    reference = make_predictor(python_name)
    errors = 0
    for i, x in enumerate(trace):
        prediction = reference.prediction
        before = observable_state(reference)
        reference.update(x)
        errors += int(prediction != x)

        assert steps[1 + 2 * i][0] == f"PREDICTION,{prediction},STATE,{before}"
        # Old 7-field UPDATED format, no FSM extras.
        assert steps[2 + 2 * i][0] == (
            f"UPDATED,STATE,{observable_state(reference)},TOTAL,{i + 1},ERRORS,{errors}"
        )

    # FSM pins stay idle in these modes.
    assert all(hw["clk"] == "0" and hw["rst"] == "0" and hw["X"] == "0"
               for _, hw in steps)


# ------------------------------------------------- 9. hardware read failures

def test_invalid_state_read_is_refused_and_latches_fault(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@SET 010", "PREDICT",
                            "PREDICT", "UPDATE,1", "STATUS"])
    assert replies_of(steps)[1:] == [
        "ERROR,HW_STATE_INVALID,010",
        "ERROR,HW_FAULT",
        "ERROR,PREDICTION_REQUIRED",
        "ERROR,HW_FAULT",
    ]
    assert all(hw["clk"] == "0" for _, hw in steps)   # never clocked a bad circuit


def test_fault_is_cleared_only_by_successful_reset(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@SET 101", "PREDICT",
                            "@SET 100", "PREDICT", "RESET,THREE_BIT_FSM", "PREDICT"])
    assert replies_of(steps)[1:] == [
        "ERROR,HW_STATE_INVALID,101",
        "ERROR,HW_FAULT",
        "OK,RESET,THREE_BIT_FSM",
        "PREDICTION,0,STATE,4",
    ]


def test_unstable_reads_are_not_reported(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@FLAKY", "PREDICT", "STATUS"])
    assert steps[1][0] == "ERROR,HW_READ_UNSTABLE"
    assert steps[2][0] == "ERROR,HW_FAULT"


def test_unstable_reads_during_reset_fail_reset(binary):
    _, steps = run(binary, ["@FLAKY", "RESET,THREE_BIT_FSM", "PREDICT"])
    assert steps[0][0] == "ERROR,HW_READ_UNSTABLE"
    assert steps[1][0] == "ERROR,HW_FAULT"


def test_reset_that_does_not_reach_100_is_reported(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "@SET 111", "@NORESET",
                            "RESET,THREE_BIT_FSM", "PREDICT"])
    assert steps[1][0] == "ERROR,RESET_FAILED,111"
    assert steps[2][0] == "ERROR,HW_FAULT"


def test_state_change_between_predict_and_update_stops_before_clocking(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "@SET 111",
                            "UPDATE,1"])
    assert steps[2][0] == "ERROR,HW_STATE_CHANGED"
    assert steps[2][1]["clk"] == "0"


def test_unstable_read_after_clock_is_not_reported_and_latches_fault(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT",
                            "@AFTERCLOCK flaky", "UPDATE,1", "STATUS", "PREDICT"])
    reply, hw = steps[2]

    assert reply == "ERROR,HW_READ_UNSTABLE"
    assert hw["clk"] == "1"                      # the one pulse did happen
    assert steps[3][0] == "ERROR,HW_FAULT"       # no counters/state reported
    assert steps[4][0] == "ERROR,HW_FAULT"


def test_invalid_state_after_clock_is_not_reported(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT",
                            "@AFTERCLOCK 010", "UPDATE,1", "STATUS"])

    assert steps[2][0] == "ERROR,HW_STATE_INVALID,010"
    assert steps[3][0] == "ERROR,HW_FAULT"


def test_corrupted_state_before_clock_refuses_to_clock(binary):
    _, steps = run(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "@STUCK t3 1",
                            "UPDATE,0"])

    assert steps[2][0] == "ERROR,HW_STATE_INVALID,101"   # t1=1, t2=0, t3 stuck
    assert steps[2][1]["clk"] == "0"


# ------------------------- end to end: firmware -> serial client -> runner

class ReplayConnection:
    """Feeds recorded firmware replies to the real BranchLabSerialClient."""

    is_open = True

    def __init__(self, replies):
        self.replies = list(replies)

    def write(self, data):
        pass

    def flush(self):
        pass

    def reset_input_buffer(self):
        pass

    def readline(self):
        return (self.replies.pop(0) + "\n").encode("ascii") if self.replies else b""

    def close(self):
        self.is_open = False


def replay(binary, trace, extra=()):
    commands = ["RESET,THREE_BIT_FSM", *extra]
    for x in trace:
        commands += ["PREDICT", f"UPDATE,{x}"]
    _, steps = run(binary, commands)
    return BranchLabSerialClient(connection=ReplayConnection(replies_of(steps)))


def test_runner_agrees_with_healthy_standin_circuit(binary):
    trace = TRACES["phases"]
    result = run_experiment(replay(binary, trace), trace, "three_bit_fsm")

    assert result["mismatches_vs_software"] == 0
    assert result["errors"] == result["software_errors"]


def test_runner_flags_a_circuit_that_ignores_the_clock(binary):
    """The firmware cannot tell a dead clock from 'no change' (it does not
    know the equations); the Python reference comparison is what catches it."""
    trace = [1, 1, 1, 0, 0, 0]
    result = run_experiment(replay(binary, trace, extra=["@NOCLOCK"]),
                            trace, "three_bit_fsm")
    assert result["mismatches_vs_software"] > 0


def test_python_reference_model_matches_standin_equations():
    """Guard for the harness stand-in itself: same transitions as ThreeBitFSM."""
    model = ThreeBitFSM()
    for x, after in zip(SPEC_X, SPEC_STATES):
        model.update(x)
        assert int(model.state_bits, 2) == after
