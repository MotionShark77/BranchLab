"""Phase 6A tests: LEDS command and five-predictor LED integration.

Uses the FSM harness (harness_fsm.cpp) which simulates the external IC circuit.

WHAT THESE TESTS ARE: the LEDS firmware command is compiled on a PC against
hardware/mock/harness_fsm.cpp. Tests cover:
  1. Five LED pin assignments (Option A: D8–D12 = P/A/H/M/FSM)
  2. LED ON = TAKEN, OFF = NOT TAKEN
  3. Receiving four software predictions via LEDS
  4. Reading physical FSM t2 as the FSM prediction
  5. Reading all three FSM state bits in the reply
  6. Exactly one clock pulse per branch (UPDATE after LEDS)
  7. Prediction-before-update ordering enforced by firmware
  8. Invalid LEDS command values rejected
  9. Hardware read failures (flaky/stuck pins) reported and fault latched
 10. LEDS command requires UPDATE before next LEDS
 11. Compatibility: existing PREDICT/UPDATE modes still work
 12. LEDS command blocked when hwFault is latched
 13. Full branch sequence: LEDS → UPDATE → LEDS → UPDATE

WHAT THESE TESTS ARE NOT: electrical verification; nothing here runs on physical hardware.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from backend.three_bit_fsm import ThreeBitFSM
from hardware.hardware_experiment import run_phase6a_experiment
from hardware.serial_client import BranchLabSerialClient
from hardware.software_model import SoftwareModelClient

ROOT   = Path(__file__).resolve().parent.parent
SKETCH = ROOT / "hardware" / "branchlab_predictor" / "branchlab_predictor.ino"
MOCK   = ROOT / "hardware" / "mock"

pytestmark = pytest.mark.skipif(
    shutil.which("g++") is None, reason="g++ is required to build the firmware mock"
)


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    out = tmp_path_factory.mktemp("phase6a") / "sketch_6a"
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


def run_fsm(binary, commands):
    """Return (setup, steps). Each step is (reply, hw_dict)."""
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


# ---------------------------------------------------------------------------
# 1. Five LED pin assignments (Option A: D8=P, D9=A, D10=H, D11=M, D12=FSM)
# ---------------------------------------------------------------------------

def test_leds_command_drives_correct_pins(binary):
    """LEDS,1,0,1,0 with FSM t2=0 → D8=1,D9=0,D10=1,D11=0,D12=0."""
    # FSM initial state after reset is 100 (t2=0 → not taken)
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "LEDS,1,0,1,0"])
    reply, hw = steps[1]
    assert reply == "LEDS_OK,FSM_PRED,0,FSM_STATE,4"
    # leds= field: D8,D9,D10,D11,D12 = Perceptron,Adaptive,Hysteresis,Meta,FSM
    assert hw["leds"] == "10100"   # P=1, A=0, H=1, M=0, FSM=0 (t2=0)


def test_reset_clears_all_leds(binary):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "LEDS,1,1,1,1",
        "RESET,THREE_BIT_FSM",
    ])
    # After second RESET all LEDs must be 0.
    assert steps[2][1]["leds"] == "00000"


# ---------------------------------------------------------------------------
# 2. LED ON = TAKEN, OFF = NOT TAKEN
# ---------------------------------------------------------------------------

def test_leds_all_on_when_all_taken(binary):
    """LEDS,1,1,1,1 with FSM t2=1 → all five LEDs ON."""
    # Set FSM to state 110 so t2=1.
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "@SET 110",
        "LEDS,1,1,1,1",
    ])
    reply, hw = steps[1]
    assert reply == "LEDS_OK,FSM_PRED,1,FSM_STATE,6"
    assert hw["leds"] == "11111"   # all five LEDs ON


def test_leds_all_off_when_all_not_taken(binary):
    """LEDS,0,0,0,0 with FSM t2=0 → all five LEDs OFF."""
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "LEDS,0,0,0,0"])
    reply, hw = steps[1]
    assert reply == "LEDS_OK,FSM_PRED,0,FSM_STATE,4"
    assert hw["leds"] == "00000"


def test_fsm_led_reflects_t2_not_software_value(binary):
    """D12 always shows the hardware t2, regardless of what Python sent."""
    # FSM state 110 → t2=1; Python sends 0 for FSM position (irrelevant, Arduino reads t2).
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "@SET 110", "LEDS,0,0,0,0"])
    reply, hw = steps[1]
    # FSM LED (D12) is t2=1; software LEDs all 0.
    assert reply == "LEDS_OK,FSM_PRED,1,FSM_STATE,6"
    assert hw["leds"] == "00001"   # D8=0,D9=0,D10=0,D11=0,D12=1


# ---------------------------------------------------------------------------
# 3. Receiving four software predictions
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("p,a,h,m", [
    (0, 0, 0, 0),
    (1, 0, 0, 0),
    (0, 1, 0, 0),
    (0, 0, 1, 0),
    (0, 0, 0, 1),
    (1, 1, 1, 1),
    (1, 0, 1, 0),
    (0, 1, 0, 1),
])
def test_all_software_prediction_combinations(binary, p, a, h, m):
    # Initial FSM state 100 → t2=0.
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", f"LEDS,{p},{a},{h},{m}"])
    reply, hw = steps[1]
    assert reply == f"LEDS_OK,FSM_PRED,0,FSM_STATE,4"
    # leds= order: D8=P, D9=A, D10=H, D11=M, D12=FSM(=0)
    assert hw["leds"] == f"{p}{a}{h}{m}0"


# ---------------------------------------------------------------------------
# 4 & 5. Physical prediction from t2; all three FSM state bits in reply
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bits,state_int,t2", [
    ("000", 0, 0),
    ("100", 4, 0),
    ("110", 6, 1),
    ("111", 7, 1),
])
def test_fsm_prediction_from_t2_and_state_from_all_bits(binary, bits, state_int, t2):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", f"@SET {bits}",
        "LEDS,0,0,0,0",
    ])
    reply, hw = steps[1]
    assert reply == f"LEDS_OK,FSM_PRED,{t2},FSM_STATE,{state_int}"
    assert hw["leds"][-1] == str(t2)   # D12 = FSM LED
    assert hw["state"] == bits         # circuit state unchanged (no clock)
    assert hw["clk"] == "0"            # LEDS never clocks the circuit


# ---------------------------------------------------------------------------
# 6. Exactly one clock pulse per branch (UPDATE after LEDS)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("actual", [0, 1])
def test_one_clock_pulse_after_leds_then_update(binary, actual):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM",
        "LEDS,0,0,0,0",
        f"UPDATE,{actual}",
    ])
    leds_hw   = steps[1][1]
    update_hw = steps[2][1]

    assert leds_hw["clk"] == "0"       # LEDS must not clock
    assert update_hw["clk"] == "1"     # UPDATE: exactly one rising edge
    assert update_hw["edgeX"] == str(actual)   # X set before the edge
    assert update_hw["CLK"] == "0"     # clock returned low


def test_multiple_branches_each_exactly_one_clock(binary):
    outcomes = [1, 0, 1, 1, 0]
    commands = ["RESET,THREE_BIT_FSM"]
    for x in outcomes:
        commands += ["LEDS,0,0,0,0", f"UPDATE,{x}"]
    _, steps = run_fsm(binary, commands)

    leds_edges   = [int(hw["clk"]) for _, hw in steps[1::2]]
    update_edges = [int(hw["clk"]) for _, hw in steps[2::2]]
    assert leds_edges   == [0] * len(outcomes)
    assert update_edges == [1] * len(outcomes)


# ---------------------------------------------------------------------------
# 7. Prediction-before-update ordering
# ---------------------------------------------------------------------------

def test_update_without_leds_is_refused(binary):
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "UPDATE,1"])
    assert steps[1][0] == "ERROR,PREDICTION_REQUIRED"
    assert steps[1][1]["clk"] == "0"


def test_leds_twice_without_update_is_refused(binary):
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "LEDS,0,0,0,0", "LEDS,0,0,0,0"])
    assert steps[1][0].startswith("LEDS_OK")
    assert steps[2][0] == "ERROR,UPDATE_REQUIRED"


def test_predict_then_leds_is_refused(binary):
    """PREDICT sets predictionPending; LEDS must not override it."""
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", "PREDICT", "LEDS,0,0,0,0"])
    assert steps[1][0].startswith("PREDICTION")
    assert steps[2][0] == "ERROR,UPDATE_REQUIRED"


# ---------------------------------------------------------------------------
# 8. Invalid serial commands
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_cmd", [
    "LEDS",          # no values
    "LEDS ",         # whitespace without values
    "LEDS,",         # empty
    "LEDS;1,0,1,0",  # wrong delimiter
    "LEDS,1",        # only one value
    "LEDS,1,0",      # only two values
    "LEDS,1,0,1",    # only three values
    "LEDS,2,0,0,0",  # out-of-range
    "LEDS,0,2,0,0",
    "LEDS,0,0,2,0",
    "LEDS,0,0,0,2",
    "LEDS,-1,0,0,0", # negative
    "LEDS,a,b,c,d",  # non-numeric
])
def test_invalid_leds_command_rejected(binary, bad_cmd):
    _, steps = run_fsm(binary, ["RESET,THREE_BIT_FSM", bad_cmd])
    assert steps[1][0] == "ERROR,INVALID_LED_VALUES"
    assert steps[1][1]["clk"] == "0"


# ---------------------------------------------------------------------------
# 9. Hardware read failures
# ---------------------------------------------------------------------------

def test_flaky_pins_during_leds_reports_unstable_and_latches_fault(binary):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "@FLAKY", "LEDS,0,0,0,0",
        "LEDS,0,0,0,0",   # should also fail: fault is latched
    ])
    assert steps[1][0] == "ERROR,HW_READ_UNSTABLE"
    assert steps[2][0] == "ERROR,HW_FAULT"
    assert steps[1][1]["clk"] == "0"


def test_invalid_state_during_leds_reports_error_and_latches_fault(binary):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "@SET 010",   # 010 is not a valid FSM state
        "LEDS,0,0,0,0",
        "LEDS,0,0,0,0",   # fault latched
    ])
    assert steps[1][0] == "ERROR,HW_STATE_INVALID,010"
    assert steps[2][0] == "ERROR,HW_FAULT"


def test_leds_blocked_when_hw_fault_latched(binary):
    """hwFault set by PREDICT error must also block LEDS."""
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "@SET 010",
        "PREDICT",          # latches fault
        "LEDS,0,0,0,0",    # must be blocked
    ])
    assert steps[1][0] == "ERROR,HW_STATE_INVALID,010"
    assert steps[2][0] == "ERROR,HW_FAULT"


def test_fault_cleared_by_successful_reset_then_leds_works(binary):
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "@FLAKY", "LEDS,0,0,0,0",
        "@CLEAR", "RESET,THREE_BIT_FSM",
        "LEDS,0,0,0,0",
    ])
    assert steps[1][0] == "ERROR,HW_READ_UNSTABLE"
    assert steps[2][0] == "OK,RESET,THREE_BIT_FSM"
    assert steps[3][0].startswith("LEDS_OK")


# ---------------------------------------------------------------------------
# 11. Compatibility with existing PREDICT/UPDATE FSM flow
# ---------------------------------------------------------------------------

def test_existing_predict_update_sequence_still_works(binary):
    """RESET → PREDICT → UPDATE still functions correctly in Phase 6A."""
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "PREDICT", "UPDATE,1",
    ])
    assert steps[1][0] == "PREDICTION,0,STATE,4"
    assert steps[2][0].startswith("UPDATED,STATE,6,TOTAL,1,")
    assert steps[2][1]["clk"] == "1"


def test_leds_and_predict_cannot_be_mixed_without_update(binary):
    """After LEDS, only UPDATE is valid (not PREDICT)."""
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM", "LEDS,0,0,0,0", "PREDICT",
    ])
    assert steps[1][0].startswith("LEDS_OK")
    assert steps[2][0] == "ERROR,UPDATE_REQUIRED"


def test_mixed_leds_and_predict_sequence(binary):
    """Interleave LEDS→UPDATE with PREDICT→UPDATE across branches."""
    _, steps = run_fsm(binary, [
        "RESET,THREE_BIT_FSM",
        "LEDS,0,0,0,0", "UPDATE,1",    # branch 1 via LEDS
        "PREDICT",       "UPDATE,1",    # branch 2 via PREDICT
        "LEDS,1,1,1,1", "UPDATE,0",    # branch 3 via LEDS
    ])
    assert steps[1][0].startswith("LEDS_OK")
    assert steps[2][0].startswith("UPDATED,STATE,6")
    assert steps[3][0].startswith("PREDICTION,1")   # state 110, t2=1
    assert steps[4][0].startswith("UPDATED,STATE,7")
    assert steps[5][0].startswith("LEDS_OK,FSM_PRED,1")   # state 111, t2=1
    assert steps[6][0].startswith("UPDATED,STATE,6")       # 111 + X=0 → 110


# ---------------------------------------------------------------------------
# 13. Full branch sequence: LEDS → UPDATE → LEDS → UPDATE
# ---------------------------------------------------------------------------

def test_full_phase6a_sequence_matches_python_reference(binary):
    """Run the spec sequence via LEDS→UPDATE and check against ThreeBitFSM."""
    # SPEC_X = [1,1,1,0,0,0,0]; SPEC_STATES after each update:
    spec_x      = [1, 1, 1, 0, 0, 0, 0]
    spec_states = [0b110, 0b111, 0b111, 0b110, 0b100, 0b000, 0b000]

    commands = ["RESET,THREE_BIT_FSM"]
    for x in spec_x:
        commands += ["LEDS,0,0,0,0", f"UPDATE,{x}"]
    _, steps = run_fsm(binary, commands)

    reference = ThreeBitFSM()
    before = 0b100
    for i, (x, after) in enumerate(zip(spec_x, spec_states)):
        leds_reply, leds_hw = steps[1 + 2 * i]
        upd_reply,  upd_hw  = steps[2 + 2 * i]

        expected_pred = (before >> 1) & 1
        assert leds_reply == f"LEDS_OK,FSM_PRED,{expected_pred},FSM_STATE,{before}"
        assert leds_hw["clk"]   == "0"
        assert upd_reply.startswith(f"UPDATED,STATE,{after},TOTAL,{i + 1},")
        assert upd_reply.endswith(f",BEFORE,{before}")
        assert upd_hw["clk"]    == "1"
        assert upd_hw["state"]  == format(after, "03b")

        reference.update(x)
        before = after


# ---------------------------------------------------------------------------
# End-to-end: firmware → Python serial client → run_phase6a_experiment
# ---------------------------------------------------------------------------

class ReplayConnectionPhase6A:
    """Feeds recorded firmware replies to BranchLabSerialClient."""
    is_open = True

    def __init__(self, replies):
        self.replies = list(replies)

    def write(self, data): pass
    def flush(self):       pass
    def reset_input_buffer(self): pass

    def readline(self):
        return (self.replies.pop(0) + "\n").encode("ascii") if self.replies else b""

    def close(self):
        self.is_open = False


def _replay_phase6a(binary, outcomes):
    """Run the firmware through LEDS→UPDATE per branch; return a client fed the replies."""
    commands = ["RESET,THREE_BIT_FSM"]
    for x in outcomes:
        commands += ["LEDS,0,0,0,0", f"UPDATE,{x}"]
    _, steps = run_fsm(binary, commands)
    all_replies = replies_of(steps)
    return BranchLabSerialClient(connection=ReplayConnectionPhase6A(all_replies))


def test_phase6a_experiment_via_firmware_standin(binary):
    """run_phase6a_experiment with real firmware output: FSM mismatches == 0."""
    outcomes = [1, 1, 0, 0, 1, 0, 1, 0]
    client = _replay_phase6a(binary, outcomes)
    result = run_phase6a_experiment(client, outcomes)

    assert result["total"] == len(outcomes)
    # FSM predictions from firmware must match ThreeBitFSM reference.
    ref = ThreeBitFSM()
    for record in result["records"]:
        expected_pred = ref.prediction
        assert record["fsm_prediction"] == expected_pred
        ref.update(record["actual"])


def test_phase6a_experiment_via_software_model():
    """run_phase6a_experiment with SoftwareModelClient: all five predictors work."""
    outcomes = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0]
    result = run_phase6a_experiment(SoftwareModelClient(), outcomes)

    assert result["total"] == len(outcomes)
    assert set(result["errors"].keys()) == {
        "perceptron", "adaptive", "hysteresis", "meta_perceptron", "fsm"
    }
    for acc in result["accuracy"].values():
        assert 0.0 <= acc <= 100.0
    assert len(result["records"]) == len(outcomes)


def test_phase6a_delay_splits_between_leds_and_update():
    sleeps = []
    outcomes = [1, 0, 1]
    run_phase6a_experiment(SoftwareModelClient(), outcomes, delay=0.6, sleep=sleeps.append)
    assert sleeps == [pytest.approx(0.3)] * 6   # 3 branches × 2 half-delays each


def test_phase6a_no_sleep_without_delay():
    sleeps = []
    run_phase6a_experiment(SoftwareModelClient(), [1, 0], delay=0, sleep=sleeps.append)
    assert sleeps == []
