"""Compiles the Arduino sketch on the PC and checks it against the backend.

For every command it checks the serial reply AND the LED pins (D2..D6).
Skipped automatically when g++ is not installed.
"""

import random
import shutil
import subprocess
from pathlib import Path

import pytest

from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)
from hardware.software_model import make_predictor, observable_state

ROOT = Path(__file__).resolve().parent.parent
SKETCH = ROOT / "hardware" / "branchlab_predictor" / "branchlab_predictor.ino"
MOCK = ROOT / "hardware" / "mock"

pytestmark = pytest.mark.skipif(
    shutil.which("g++") is None, reason="g++ is required to build the firmware mock"
)

MODES = {"two_bit": "TWO_BIT", "perceptron": "PERCEPTRON"}

TRACES = {
    "loop": loop_workload(8),
    "alternating": alternating_workload(20),
    "mostly_not_taken": mostly_not_taken_workload(20),
    "nested": nested_loop_workload(3, 4),
    "long_alternating": alternating_workload(300),
    "long_loops": loop_workload(5) * 80,
    "random_a": [random.Random(1).randint(0, 1) for _ in range(500)],
    "random_b": [random.Random(2).randint(0, 1) for _ in range(500)],
    "phases": [1] * 60 + [0] * 60 + alternating_workload(60) + [1] * 30,
}


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    out = tmp_path_factory.mktemp("firmware") / "sketch"
    subprocess.run(
        [
            "g++", "-O1", "-w",
            "-I", str(MOCK),
            f'-DINO="{SKETCH}"',
            str(MOCK / "harness.cpp"),
            "-o", str(out),
        ],
        check=True,
    )
    return out


def run_firmware(binary, commands):
    completed = subprocess.run(
        [str(binary)],
        input="\n".join(commands) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    lines = completed.stdout.splitlines()
    assert lines[0] == "READY,BranchLab,1"
    body = lines[1:]
    # Each command yields one reply line followed by one PINS line.
    return [(body[i], body[i + 1]) for i in range(0, len(body), 2)]


def parse_pins(line):
    assert line.startswith("PINS,")
    return [int(c) for c in line.split(",")[1]]  # [D12, D11, D10, D9, D8] = [FSM, Meta, Hysteresis, Adaptive, Perceptron]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("name", TRACES)
def test_firmware_matches_backend_and_leds(binary, mode, name):
    trace = TRACES[name]
    commands = [f"RESET,{MODES[mode]}"]
    for actual in trace:
        commands += ["PREDICT", f"UPDATE,{actual}"]

    replies = run_firmware(binary, commands)
    assert replies[0][0] == f"OK,RESET,{MODES[mode]}"

    reference = make_predictor(mode)
    errors = 0

    for index, actual in enumerate(trace):
        predict_reply, predict_pins = replies[1 + 2 * index]
        update_reply, update_pins = replies[2 + 2 * index]

        prediction = reference.prediction
        state_before = observable_state(reference)
        reference.update(actual)
        state_after = observable_state(reference)
        miss = int(prediction != actual)
        errors += miss

        assert predict_reply == f"PREDICTION,{prediction},STATE,{state_before}"
        assert update_reply == (
            f"UPDATED,STATE,{state_after},TOTAL,{index + 1},ERRORS,{errors}"
        )

        # Phase 6A: LEDs are driven only by the LEDS command.
        # PREDICT and UPDATE leave all five LED pins unchanged (at 0 after RESET).
        assert parse_pins(predict_pins) == [0, 0, 0, 0, 0]
        assert parse_pins(update_pins) == [0, 0, 0, 0, 0]


def test_reset_turns_all_leds_off(binary):
    replies = run_firmware(
        binary, ["RESET,TWO_BIT", "PREDICT", "UPDATE,1", "RESET,TWO_BIT"]
    )

    assert parse_pins(replies[-1][1]) == [0, 0, 0, 0, 0]


def test_protocol_errors(binary):
    replies = run_firmware(
        binary,
        ["PING", "UPDATE,1", "PREDICT", "PREDICT", "UPDATE,5", "RESET,META", "BOGUS"],
    )
    text = [reply for reply, _ in replies]

    assert text == [
        "PONG,BranchLab,1",
        "ERROR,PREDICTION_REQUIRED",
        "PREDICTION,0,STATE,0",
        "ERROR,UPDATE_REQUIRED",
        "ERROR,INVALID_OUTCOME",
        "ERROR,UNKNOWN_PREDICTOR",
        "ERROR,UNKNOWN_COMMAND",
    ]
