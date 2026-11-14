# BranchLab Phase 6C: Physical Hardware Testing & Validation Guide

**Target Audience:** Teammate responsible for breadboard assembly, instrumented verification, and physical hardware validation.  
**Objective:** Validate the physical Three-Bit FSM circuit, Arduino Uno firmware, five-LED prediction display, and Python hardware-in-the-loop experiment runner on real hardware.

---

## 1. Project Architecture Overview

BranchLab is a hardware-in-the-loop branch prediction benchmarking environment. It benchmarks **five distinct branch predictors**:
1. **Perceptron Predictor** (Python software model, history length 8, threshold 10)
2. **Adaptive Two-Level Predictor** (Python software model, 4-bit global history register, 16 2-bit saturating counters)
3. **Hysteresis Consecutive-Miss Predictor** (Python software model, direction bit + 2-miss threshold)
4. **Meta-Perceptron Combiner** (Python software model combining Perceptron, Adaptive, and Hysteresis with learned weights)
5. **Physical Three-Bit FSM Predictor** (Hardware circuit composed of discrete 74HC-series digital logic ICs and clocked via Arduino Uno)

### Hardware-in-the-Loop Workflow
For each branch in a trace:
1. Python evaluates all four software predictors based on current history/state.
2. Python issues `LEDS,<p>,<a>,<h>,<m>` over USB serial (9600 baud).
3. The Arduino reads the digital level of physical pin **D6 (t2)** from the external IC circuit, sets the prediction handshake (`predictionPending = true`), drives the five prediction LEDs on **D8–D12**, and returns `LEDS_OK,FSM_PRED,<t2>,FSM_STATE,<state>`.
4. Python logs the predictions from all five predictors.
5. Python sends `UPDATE,<actual>` over serial.
6. The Arduino sets branch outcome signal **X (D2)**, waits 10 µs, pulses **CLK (D3)** HIGH for 10 µs, waits 10 µs, samples the new state on **t1–t3 (D5–D7)**, and returns `UPDATED,STATE,<s_after>,...`.
7. Python updates its four software predictor models and records statistics.

---

## 2. Hardware Bill of Materials (BOM)

| Component | Quantity | Specification / Description |
|---|---|---|
| **Microcontroller** | 1 | Arduino Uno R3 (ATmega328P) with USB-A to USB-B cable |
| **Dual D Flip-Flops** | 2 | 74HC74 (74HCT74 acceptable; CMOS levels required) |
| **Quad 2-Input AND Gates** | 1 | 74HC08 |
| **Hex Inverter** | 1 | 74HC04 (used for gate logic / active-low conditioning) |
| **LEDs (5 mm)** | 5 | Standard T-1 3/4 LEDs (e.g., Red, Yellow, Green, Blue, or uniform color) |
| **Resistors** | 5 | 220 Ω (or 330 Ω), 1/4 W, 5% carbon film (current limiters for LEDs) |
| **Pull-down / Pull-up Resistors** | 2 | 10 kΩ, 1/4 W (recommended for CLK pull-down and RESET_N pull-up) |
| **Decoupling Capacitors** | 4 | 0.1 µF (100 nF) ceramic disc/monolithic (one per IC VCC-to-GND) |
| **Breadboard & Jumpers** | 1+ | Solderless breadboard (830 tie-point) and assorted jumper wires |
| **Test Equipment** | — | Multimeter (DC voltage / continuity) and 2-channel Digital Oscilloscope or Logic Analyzer |

---

## 3. Pin Assignments & Circuit Interface

### A. External Three-Bit FSM Circuit Interface (Pins D2–D7 — FIXED)
> **CRITICAL RESTRICTION:** Do **NOT** modify or reassign pins D2–D7. These are fixed by the firmware and hardware design.

| Arduino Pin | Direction | Signal Name | Connected IC Pin / Function |
|---|---|---|---|
| **D2** | Output | **X** | Actual branch outcome driven to circuit (0 = Not Taken, 1 = Taken). Set before CLK. |
| **D3** | Output | **CLK** | FSM Clock. Normally LOW; Arduino pulses HIGH on branch update. |
| **D4** | Output | **RESET_N** | Active-low asynchronous reset pulse. Normally HIGH; pulses LOW on reset command. |
| **D5** | Input | **t1** | Flip-Flop 1 Q output (State bit 1). **Never driven by Arduino.** |
| **D6** | Input | **t2** | Flip-Flop 2 Q output (State bit 2). **Prediction output = t2.** |
| **D7** | Input | **t3** | Flip-Flop 3 Q output (State bit 3). **Never driven by Arduino.** |

### B. Five-LED Prediction Display (Pins D8–D12 — Option A)
Wiring: `Arduino Pin -> 220 Ω Resistor -> LED Anode (long leg); LED Cathode (short leg) -> GND`.  
**Logic convention:** `HIGH (5 V) = LED ON = Predicted TAKEN`, `LOW (0 V) = LED OFF = Predicted NOT TAKEN`.

| Arduino Pin | Indicator | Predictor Monitored | Data Source |
|---|---|---|---|
| **D8** | LED 1 | **Perceptron** | Software prediction (via Python `LEDS` command) |
| **D9** | LED 2 | **Adaptive** | Software prediction (via Python `LEDS` command) |
| **D10** | LED 3 | **Hysteresis** | Software prediction (via Python `LEDS` command) |
| **D11** | LED 4 | **Meta-Perceptron** | Software prediction (via Python `LEDS` command) |
| **D12** | LED 5 | **Three-Bit FSM** | **Physical circuit measurement (`t2` read from D6)** |

---

## 4. FSM Design, State Encoding & Boolean Equations

The physical predictor implements a **4-state saturating counter** embedded within 3 physical flip-flop bits ($t_1, t_2, t_3$):

### Valid Reachable States
| State Bits ($t_1 t_2 t_3$) | Integer Value | Prediction ($t_2$) | Architectural Meaning |
|---|---|---|---|
| `000` | 0 | 0 (Not Taken) | **Strongly Not Taken** |
| `100` | 4 | 0 (Not Taken) | **Weakly Not Taken (RESET STATE)** |
| `110` | 6 | 1 (Taken) | **Weakly Taken** |
| `111` | 7 | 1 (Taken) | **Strongly Taken** |

*Note: States `001`, `010`, `011`, and `101` are invalid/transient. If sampled by Arduino, the firmware latches a hardware fault (`ERROR,HW_STATE_INVALID,xxx`).*

### Next-State Transition Equations
$$t_{1,\text{next}} = X \lor t_2$$
$$t_{2,\text{next}} = (X \land t_1) \lor t_3$$
$$t_{3,\text{next}} = X \land t_2$$

### Canonical State Transition Sequence (Reference Benchmark)
Starting from reset state `100`:
1. Outcome $X=1 \implies$ State becomes `110` (Weakly Taken, pred=1)
2. Outcome $X=1 \implies$ State becomes `111` (Strongly Taken, pred=1)
3. Outcome $X=1 \implies$ State remains `111` (Saturates at Strongly Taken, pred=1)
4. Outcome $X=0 \implies$ State becomes `110` (Weakly Taken, pred=1)
5. Outcome $X=0 \implies$ State becomes `100` (Weakly Not Taken, pred=0)
6. Outcome $X=0 \implies$ State becomes `000` (Strongly Not Taken, pred=0)
7. Outcome $X=0 \implies$ State remains `000` (Saturates at Strongly Not Taken, pred=0)

---

## 5. Circuit Inspection & Pre-Power Checklist

Before applying power to the Arduino or breadboard, complete this step-by-step physical inspection:

- [ ] **Power Isolation:** Arduino USB cable disconnected from computer; external DC supplies turned OFF.
- [ ] **Common Ground:** Breadboard GND rail connected directly to Arduino GND pin.
- [ ] **IC VCC & GND:**
  - 74HC74 #1: Pin 14 = +5 V, Pin 7 = GND.
  - 74HC74 #2: Pin 14 = +5 V, Pin 7 = GND.
  - 74HC08: Pin 14 = +5 V, Pin 7 = GND.
  - 74HC04: Pin 14 = +5 V, Pin 7 = GND.
- [ ] **Decoupling Capacitors:** Place a 0.1 µF ceramic capacitor between pin 14 (VCC) and pin 7 (GND) directly across each IC body.
- [ ] **Unused Inputs Tied:** All unused inputs on the 74HC ICs (e.g. unused flip-flop D/CLK/PRE/CLR or unused AND gates) are tied to VCC or GND. *Do not leave CMOS inputs floating!*
- [ ] **Asynchronous Preset/Clear Pins on 74HC74:**
  - In normal operation, preset ($\overline{\text{PRE}}$) and clear ($\overline{\text{CLR}}$) must be HIGH (inactive).
  - On reset ($RESET\_N$ LOW): Flip-flop 1 ($t_1$) preset is activated ($\implies t_1=1$); Flip-flops 2 and 3 ($t_2, t_3$) clears are activated ($\implies t_2=0, t_3=0$). Ensure $RESET\_N$ pulse reaches $1\overline{\text{PRE}}$ on FF1, and $2\overline{\text{CLR}}$ / $1\overline{\text{CLR}}$ on FF2/FF3.
- [ ] **LED Resistors:** Every LED (D8–D12) has an inline 220 Ω resistor in series. No LED is connected directly across 5 V and GND.
- [ ] **No Short Circuits:** Using a multimeter in continuity mode, verify 0 Ω between all GND points and **infinite resistance** between VCC (+5 V) and GND.

---

## 6. Power-On Safety & Initial Check

1. Connect Arduino Uno via USB to PC.
2. Confirm the green "ON" LED on the Arduino illuminates solidly.
3. Measure voltage with a digital multimeter:
   - Arduino 5 V rail to GND: **4.85 V – 5.15 V**.
   - Breadboard VCC to GND at each IC pin 14: **4.85 V – 5.15 V**.
4. Check IC temperatures by gently touching with fingers: none of the ICs should feel warm. If any IC warms up, immediately disconnect USB and re-check pin 14 / pin 7 polarity.
5. Check initial pin idle levels:
   - Pin D3 (CLK): **0 V** (LOW)
   - Pin D4 (RESET_N): **5 V** (HIGH)
   - Pin D2 (X): **0 V** (LOW)

---

## 7. Firmware Upload Procedure

1. Launch **Arduino IDE** (v1.8.x or v2.x).
2. Open the sketch located at:
   ```text
   hardware/branchlab_predictor/branchlab_predictor.ino
   ```
3. Connect the Arduino Uno via USB.
4. In the IDE menu:
   - **Tools > Board:** select **Arduino Uno**.
   - **Tools > Port:** select the active serial port (e.g., `COM3`, `COM4` on Windows; `/dev/ttyUSB0` or `/dev/cu.usbmodem*` on macOS/Linux).
5. Click **Verify (Checkmark)** to compile. Confirm compilation finishes without errors or warnings.
6. Click **Upload (Arrow)** to flash the firmware.
7. **Observe Power-Up LED Self-Test:** Immediately upon upload completion or reset, pins D8 through D12 will light up sequentially for 120 ms each. Verify that all five LEDs light up in order:
   `D8 -> D9 -> D10 -> D11 -> D12 -> OFF`.

---

## 8. Serial Terminal Verification (Manual Smoke Test)

Open **Serial Monitor** in Arduino IDE (or a terminal emulator like PuTTY):
- Baud rate: **9600 baud**
- Line ending: **Newline (`\n`)** or **Both NL & CR (`\r\n`)**

Execute the following commands in exact order:

| Step | Send Command | Expected Response | Observed Action / LEDs |
|---|---|---|---|
| **1** | `PING` | `PONG,BranchLab,1` | Firmware identity check |
| **2** | `STATUS` | `STATUS,Two-Bit Counter,0,0,0` | Default boot state |
| **3** | `RESET,THREE_BIT_FSM` | `OK,RESET,THREE_BIT_FSM` | Circuit reset pulse generated; state 100 read back |
| **4** | `STATUS` | `STATUS,Three-Bit FSM (hardware),4,0,0` | Confirms current FSM state = 4 (`100`) |
| **5** | `LEDS,0,0,0,0` | `LEDS_OK,FSM_PRED,0,FSM_STATE,4` | LEDs D8–D12 all OFF; FSM pred=0 read from t2 |
| **6** | `UPDATE,1` | `UPDATED,STATE,6,TOTAL,1,ERRORS,1,ACTUAL,1,BEFORE,4` | Clock pulse sent with X=1; state moves to 6 (`110`) |
| **7** | `LEDS,1,1,1,1` | `LEDS_OK,FSM_PRED,1,FSM_STATE,6` | LEDs D8–D12 all ON; FSM pred=1 read from t2 |
| **8** | `UPDATE,1` | `UPDATED,STATE,7,TOTAL,2,ERRORS,1,ACTUAL,1,BEFORE,6` | Clock pulse sent with X=1; state moves to 7 (`111`) |
| **9** | `LEDS,0,1,0,1` | `LEDS_OK,FSM_PRED,1,FSM_STATE,7` | D8=OFF, D9=ON, D10=OFF, D11=ON, D12=ON |
| **10** | `UPDATE,0` | `UPDATED,STATE,6,TOTAL,3,ERRORS,2,ACTUAL,0,BEFORE,7` | Clock pulse sent with X=0; state moves to 6 (`110`) |

> **CLOSE THE ARDUINO SERIAL MONITOR BEFORE PROCEEDING TO PYTHON.** Python cannot open the COM port if the Arduino IDE monitor is occupying it.

---

## 9. Python Automated Test Suite Run

From your terminal in the project directory, activate the Python environment and run the complete test suite:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
python -m pytest -v
```

Confirm that all tests pass. In an environment with `g++` available, all **361 tests** will run and pass.

---

## 10. Hardware-in-the-Loop Experiment Execution

Run the Phase 6A/6B hardware experiment runner:

### A. List Serial Ports
```bash
python -m hardware.phase6a_runner --list-ports
```
Note the device port string (e.g. `COM3` on Windows or `/dev/cu.usbmodem1101` on macOS).

### B. Run Workload Traces on Hardware
Execute each standard branch workload at human-readable speed (`--delay 0.6` s per branch) so the LEDs can be visually monitored:

1. **Loop Workload (repeated inner loop):**
   ```bash
   python -m hardware.phase6a_runner --port COM3 --workload loop --length 16 --repeat 2 --delay 0.6 --output results/hardware_loop.json
   ```

2. **Alternating Workload (0, 1, 0, 1, ...):**
   ```bash
   python -m hardware.phase6a_runner --port COM3 --workload alternating --length 20 --delay 0.6 --output results/hardware_alternating.json
   ```

3. **Mostly Not Taken Workload:**
   ```bash
   python -m hardware.phase6a_runner --port COM3 --workload mostly_not_taken --length 20 --delay 0.6 --output results/hardware_mostly_not_taken.json
   ```

4. **Nested Loop Workload:**
   ```bash
   python -m hardware.phase6a_runner --port COM3 --workload nested_loop --length 10 --repeat 2 --delay 0.6 --output results/hardware_nested_loop.json
   ```

5. **Full-Speed Benchmark Run (delay = 0):**
   ```bash
   python -m hardware.phase6a_runner --port COM3 --workload loop --length 200 --delay 0 --output results/hardware_full_speed.json
   ```

---

## 11. Expected Experimental Results

When the hardware is operating correctly:
- The terminal dashboard displays:
  - Software predictions from Perceptron, Adaptive, Hysteresis, and Meta-Perceptron.
  - Physical prediction marked `[physical IC read]`.
  - Current physical state bits `t1t2t3` matching the expected transitions.
- **Accuracy Agreement:** The physical Three-bit FSM predictor accuracy should match the Python `ThreeBitFSM` reference model with **0 mismatches**.
- **JSON Output:** Every saved JSON file must record `"source": "phase6a_experiment"`, containing the full trace of records with `"fsm_state_before"` and `"fsm_state_after"`.

---

## 12. Troubleshooting Guide

| Symptom | Probable Cause | Corrective Action |
|---|---|---|
| `ERROR,RESET_FAILED,xxx` | Circuit does not settle in `100` upon reset pulse | Check $RESET\_N$ connection to FF1 PRE and FF2/FF3 CLR. Verify active-low inputs are not held HIGH or floating. |
| `ERROR,HW_READ_UNSTABLE` | Pins read inconsistently between consecutive samples | Check breadboard wire seating; look for loose jumper wires on D5, D6, D7. Verify 0.1 µF bypass capacitors are in place. |
| `ERROR,HW_STATE_INVALID,xxx` | Circuit reached non-reachable state (`001`, `010`, `011`, `101`) | Verify gate logic wiring: $t_1'=X \lor t_2$, $t_2'=(X \land t_1) \lor t_3$, $t_3'=X \land t_2$. Check for swapped AND/OR gate outputs. |
| `ERROR,HW_STATE_CHANGED` | Circuit state changed without clock pulse | Noise or spurious edges on CLK line (D3). Add a 10 kΩ pull-down resistor from D3 to GND. |
| `ERROR,HW_FAULT` | Latched fault from prior failure | Issue `RESET,THREE_BIT_FSM` to clear the fault latch. Check underlying electrical issue. |
| LED does not light when predicted TAKEN | Reversed LED polarity or loose resistor | Check LED orientation: anode (longer leg) to resistor/Arduino pin, cathode to GND. Test LED with 5 V through 220 Ω. |
| Arduino serial port disconnected or unavailable | Serial Monitor open in Arduino IDE, or USB power drop | Close Arduino IDE Serial Monitor. Try a different USB port or powered USB hub. |

---

## 13. Phase 6C Required Teammate Deliverables

Upon completing the physical testing session, the teammate must return the following evidence:

1. **Hardware Measurement Files:**
   - Saved JSON files for each workload:
     - `results/hardware_loop.json`
     - `results/hardware_alternating.json`
     - `results/hardware_mostly_not_taken.json`
     - `results/hardware_nested_loop.json`
     - `results/hardware_full_speed.json`
2. **Photographic & Video Evidence:**
   - Clear photograph of breadboard showing ICs, bypass capacitors, wiring, and LED array.
   - Short video clip (3–5 seconds) showing LEDs cycling during the power-on self test and during a branch workload.
3. **Completed Test Results Table (Template below):**

### Physical Validation Results Log Template

```markdown
### Hardware Test Run Log — Date: [YYYY-MM-DD]
- Operator Name: [Your Name]
- Arduino Uno Model & Chip: [e.g., Uno R3 DIP ATmega328P]
- Logic Family Used: [e.g., Texas Instruments 74HC74N, 74HC08N, 74HC04N]
- Supply Voltage Measured at Breadboard Rail: [____ V]

| Workload | Length | Total Branches | Physical FSM Accuracy (%) | Reference Model Accuracy (%) | Mismatches vs Model | Status (PASS/FAIL) |
|---|---|---|---|---|---|---|
| loop | 32 | 32 | | | 0 | |
| alternating | 20 | 20 | | | 0 | |
| mostly_not_taken | 20 | 20 | | | 0 | |
| nested_loop | 60 | 60 | | | 0 | |
| full_speed (loop) | 200 | 200 | | | 0 | |

Observations / Hardware Notes:
- Power-on LED sequence observed: [YES / NO]
- Any unstable reads or reset failures: [None / Description]
```
