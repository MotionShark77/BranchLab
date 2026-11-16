# BranchLab Hardware: Five-Predictor LED Display & Physical FSM

An Arduino Uno interfaces with a physical 3-bit hardware branch predictor circuit (built from 74HC-series logic ICs) and controls 5 LEDs to display predictions from all five BranchLab predictors.

Python computes the 4 software predictors and sends them over USB serial. Arduino reads the 5th prediction from the physical FSM circuit output (`t2`), drives all 5 LEDs, and coordinates the hardware state updates.

## 1. Pin Map

> **Pending Physical Breadboard Confirmation:** Ensure your physical breadboard matches the pin assignments below. Note that earlier draft documentation referenced D2–D6 for LEDs; the firmware uses **D8–D12** for LEDs, leaving **D2–D7** dedicated to the external IC circuit.

### Physical Three-Bit FSM Circuit (Fixed, D2–D7)
| Pin | Direction | Signal | Description |
|---|---|---|---|
| D2 | Output | X | Actual branch outcome driven to external ICs |
| D3 | Output | CLK | Clock pulse (rising edge on branch update) |
| D4 | Output | RESET_N | Active-low asynchronous reset pulse |
| D5 | Input | t1 | State bit 1 from external flip-flop (never driven) |
| D6 | Input | t2 | State bit 2 from external flip-flop (**Prediction = t2**) |
| D7 | Input | t3 | State bit 3 from external flip-flop (never driven) |

### Five Predictor LEDs (Option A: D8–D12)
Arduino pin -> 220 Ω resistor -> LED anode (+); cathode (-) -> GND.  
**LED ON = TAKEN, LED OFF = NOT TAKEN.**

| Pin | LED | Predictor | Source |
|---|---|---|---|
| D8 | LED 1 | **Perceptron** | Software (Python) |
| D9 | LED 2 | **Adaptive** | Software (Python) |
| D10 | LED 3 | **Hysteresis** | Software (Python) |
| D11 | LED 4 | **Meta-Perceptron** | Software (Python) |
| D12 | LED 5 | **Three-Bit FSM** | **Hardware IC read (`t2`)** |

*Note: Diagnostic indicators (actual outcome, miss flag, counter state) are now displayed in the terminal dashboard.*

---

## 2. Serial Protocol (Phase 6A)

Communication: 9600 baud, 8N1, newline-terminated ASCII.

### Commands & Responses
| Command | Response | Notes |
|---|---|---|
| `PING` | `PONG,BranchLab,1` | Connection check |
| `RESET,<MODE>` | `OK,RESET,<MODE>` | Modes: `TWO_BIT`, `PERCEPTRON`, `THREE_BIT_FSM` |
| `LEDS,<p>,<a>,<h>,<m>` | `LEDS_OK,FSM_PRED,<pred>,FSM_STATE,<state>` | Sends 4 SW predictions; Arduino reads HW `t2`, drives D8–D12, sets prediction handshake |
| `UPDATE,<0\|1>` | `UPDATED,STATE,<s_after>,TOTAL,<t>,ERRORS,<e>[,ACTUAL,<x>,BEFORE,<s_before>]` | Clocks physical FSM with actual branch outcome `x` |
| `PREDICT` | `PREDICTION,<pred>,STATE,<state>` | Legacy single-predictor mode |
| `STATUS` | `STATUS,<name>,<state>,<total>,<errors>` | Status query |

### Error Responses
- `ERROR,UNKNOWN_COMMAND` — Unrecognized command.
- `ERROR,INVALID_LED_VALUES` — Non-binary or missing arguments in `LEDS`.
- `ERROR,UPDATE_REQUIRED` — Command issued while prediction is already pending.
- `ERROR,PREDICTION_REQUIRED` — `UPDATE` issued without prior prediction handshake.
- `ERROR,INVALID_OUTCOME` — `UPDATE` outcome not 0 or 1.
- `ERROR,HW_READ_UNSTABLE` — Inconsistent readings across consecutive samples of `t1–t3`.
- `ERROR,HW_STATE_INVALID,<bits>` — Reading not one of the 4 valid states (000, 100, 110, 111).
- `ERROR,RESET_FAILED,<bits>` — Reset did not return circuit to 100.
- `ERROR,HW_STATE_CHANGED` — State moved between prediction and clocking without an edge.
- `ERROR,HW_FAULT` — Latched fault; all operations blocked until successful `RESET,THREE_BIT_FSM`.

---

## 3. Running Hardware Experiments (Phase 6B / 6C)

For detailed physical setup, wiring inspection, power safety, and measurement protocols, consult [`TEAMMATE_6C_TESTING.md`](../TEAMMATE_6C_TESTING.md).

### CLI Runner with Terminal Dashboard
Run from the repository root:

```bash
# 1. List available serial ports:
python -m hardware.phase6a_runner --list-ports

# 2. Run simulation mode (no hardware required):
python -m hardware.phase6a_runner --simulate --workload loop --length 20

# 3. Run hardware experiment on connected Arduino:
python -m hardware.phase6a_runner --port COM3 --workload alternating --delay 0.6
```

Parameters:
- `--port PORT`: Serial port device name.
- `--simulate`: Use Python reference models (including FSM software model).
- `--workload`: Workload trace (`loop`, `alternating`, `mostly_not_taken`, `nested_loop`).
- `--length`: Trace length (default 20).
- `--repeat`: Repetitions (default 1).
- `--delay`: Seconds per branch (default 0.6 s so LEDs are human-readable; 0 for full speed).
- `--output`: Filepath for detailed JSON export (default `hardware/results_phase6a.json`).

### Terminal Dashboard Output
At each branch or summary, the dashboard displays:
- Current branch index and actual outcome.
- Predictions from all 5 predictors (with explicit `[SW]` vs `[HW]` labels and tags).
- Correct / incorrect flags.
- Physical FSM state (`t1t2t3` bit string and integer representation).
- Progress bar and accuracy percentage for each predictor.
- Overall average accuracy.

---

## 4. Testing

Run pytest across the complete test suite (394 automated tests):
```bash
./.venv/bin/python -m pytest
```

Mock tests compile the Arduino sketch on PC using standard C++ to test protocol handling, timing, and pin interactions without physical hardware. Unit tests in `tests/test_firmware.py`, `tests/test_firmware_fsm.py`, and `tests/test_phase6a_leds.py` verify all Option A commands and discrete IC pin directions.
