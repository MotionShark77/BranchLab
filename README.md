# BranchLab: Hardware-in-the-Loop Branch Predictor

BranchLab is a computer architecture and digital logic engineering project that benchmarks and compares **five branch prediction mechanisms**:
- **Four dynamic software predictors** written in Python (Perceptron, Adaptive, Hysteresis, and Meta-Perceptron).
- **One physical hardware predictor** implemented as a discrete 3-bit finite-state machine (FSM) using 74HC-series digital logic ICs and driven via an Arduino Uno.
- A **Python reference model** of the FSM (`ThreeBitFSM`) provides ground truth for software verification and hardware comparison.
- An **Option A five-LED display** on the Arduino (D8–D12) visualizes real-time predictions directly on hardware.

> **Verification Status:** All benchmark numbers and performance plots in the repository are software simulations. The Arduino firmware and FSM digital logic have been verified through automated PC mock harnesses. Physical validation on real breadboard hardware is specified for **Phase 6C** (see [`TEAMMATE_6C_TESTING.md`](TEAMMATE_6C_TESTING.md)).

---

## 1. Features

- **Five Predictor Implementations:**
  1. *Perceptron Predictor:* History length 8, threshold 10, signed weights.
  2. *Adaptive Predictor:* Two-level predictor with a 4-bit global history register and 16 2-bit saturating counters.
  3. *Hysteresis Predictor:* Consecutive-miss counter design with direction flipping.
  4. *Meta-Perceptron Predictor:* Hybrid combiner dynamically weighting base predictions.
  5. *Three-Bit FSM Predictor:* 4-state saturating FSM implemented in 3 physical bits ($t_1, t_2, t_3$) with next-state logic in external 74HC ICs.
- **Hardware-in-the-Loop Coordination:** Python orchestrates workload generation, sends predictions via serial to Arduino, triggers hardware clock pulses on branch resolution, and verifies output branch-by-branch.
- **Real-Time Terminal Dashboard:** Pure-Python terminal UI displaying live per-branch predictions, actual outcomes, FSM state bits, and accuracy bars without third-party graphical dependencies.
- **Comparative Benchmarking Engine:** Unified runner (`backend/comparison.py`) producing CSV tables, JSON raw trace logs, and four publication-quality matplotlib charts.
- **Robust Mock Testing Framework:** C++ mock harness allowing PC-side compilation and automated verification of Arduino firmware, serial protocol, error handling, and pin directions without physical hardware attached.

---

## 2. System Architecture

```text
+-----------------------------------------------------------------------------------+
|                                  HOST PC (Python)                                 |
|                                                                                   |
|  [ Workloads ] ---> [ Four Software Predictor Models ]                            |
|                     - Perceptron (history=8, threshold=10)                        |
|                     - Adaptive (4-bit GHR, 16 PHT counters)                       |
|                     - Hysteresis (direction + 2-miss threshold)                   |
|                     - Meta-Perceptron (linear combiner)                           |
|                                                                                   |
|  [ ThreeBitFSM Reference Model ] <---> [ Benchmark & Terminal Dashboard ]        |
|                                                     |                             |
|                                                     | USB Serial (9600 baud)      |
+-----------------------------------------------------|-----------------------------+
                                                      |
                                                      v
+-----------------------------------------------------------------------------------+
|                                   ARDUINO UNO R3                                  |
|   Firmware: hardware/branchlab_predictor/branchlab_predictor.ino                  |
|                                                                                   |
|   - Five-LED Prediction Display (Option A):                                       |
|       D8 (Perceptron), D9 (Adaptive), D10 (Hysteresis), D11 (Meta), D12 (FSM)     |
|   - Physical FSM Control Lines:                                                   |
|       Outputs: D2 (Outcome X), D3 (Clock CLK), D4 (Reset RESET_N)                  |
|       Inputs:  D5 (t1), D6 (t2 = PREDICTION), D7 (t3)                             |
+-----------------------------------------------------------------------------------+
                                                      |
                                                      v
+-----------------------------------------------------------------------------------+
|                       EXTERNAL PHYSICAL IC CIRCUIT (Breadboard)                   |
|   Components: 2x 74HC74, 1x 74HC08, 1x 74HC04                                     |
|   Next-State Logic:                                                               |
|     t1' = X OR t2  |  t2' = (X AND t1) OR t3  |  t3' = X AND t2                   |
|   Reachable States: 000 (Strongly NT), 100 (Weakly NT), 110 (Weakly T), 111 (ST)  |
+-----------------------------------------------------------------------------------+
```

---

## 3. Predictor Specifications

| # | Predictor | Name Token | State Variables | Prediction Rule | Training / Update Rule | Implementation |
|---|---|---|---|---|---|---|
| 1 | **Perceptron** | `perceptron` | 9 signed 16-bit weights, 8-bit history | Taken if score $\ge 0$ | Train if wrong or $\|score\| \le 10$; shift history | Python + Arduino |
| 2 | **Adaptive** | `adaptive` | 4-bit GHR, 16 2-bit counters | MSB of PHT counter at index GHR | Increment/decrement counter; shift outcome into GHR | Python SW |
| 3 | **Hysteresis** | `hysteresis` | Direction bit, 1-bit contrary counter | Current direction bit | Match resets counter; 2 consecutive misses flip direction | Python SW |
| 4 | **Meta-Perceptron** | `meta_perceptron` | 4 weights ($w_0..w_3$), owns 3 base instances | Taken if score $\ge 0$ | Perceptron update on $[\text{bias}, p, a, h]$; update bases | Python SW |
| 5 | **Three-Bit FSM** | `three_bit_fsm` | Bits $t_1, t_2, t_3$ (Reset: `100`) | Output bit $t_2$ | $t_1'=X \lor t_2$, $t_2'=(X \land t_1) \lor t_3$, $t_3'=X \land t_2$ | Python Model + 74HC ICs |

---

## 4. Software & Hardware Requirements

### Software
- **Python:** 3.10+ (tested through 3.14)
- **Core Dependencies:** `numpy`, `matplotlib`, `pandas`, `pyserial` (see [`requirements.txt`](requirements.txt))
- **Development/Test Dependencies:** `pytest`, `pytest-cov`, `ruff` (see [`requirements-dev.txt`](requirements-dev.txt))
- **C++ Compiler (Optional for mock tests):** `g++` (GCC) or MinGW / Clang (firmware mock tests automatically run when `g++` is detected)
- **Arduino Toolchain (For flashing):** Arduino IDE 1.8+ or Arduino CLI

### Hardware (For Physical Testing Phase 6C)
- 1 × Arduino Uno R3 (ATmega328P) with USB cable
- 2 × 74HC74 Dual D-type positive-edge-triggered flip-flops
- 1 × 74HC08 Quad 2-input AND gates
- 1 × 74HC04 Hex inverters
- 5 × LEDs (5 mm, standard)
- 5 × 220 Ω resistors (LED current limiters)
- 2 × 10 kΩ resistors (pull-up / pull-down)
- 4 × 0.1 µF ceramic bypass capacitors
- Solderless breadboard and jumper wires

---

## 5. Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/branch-predictor.git
   cd branch-predictor
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # Windows PowerShell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements-dev.txt
   ```

---

## 6. Simulation Instructions (No Hardware Required)

You can run full simulations of all predictors and workloads without any Arduino attached.

### A. Run the Interactive Workload Simulator
```bash
python main.py
```

### B. Run the Five-Predictor Comparative Benchmark
```bash
# Run all five predictors across all synthetic workloads
python -m backend.comparison

# Export benchmark results to CSV, JSON, and PNG charts:
python -m backend.comparison --export --plots --output-dir results/my_benchmark_run
```

### C. Run the Phase 6A/6B Hardware-in-the-Loop Simulation with Live Dashboard
```bash
# Simulate Phase 6A/6B execution using the software reference models
python -m hardware.phase6a_runner --simulate --workload loop --length 20 --delay 0
```

---

## 7. Physical Hardware Instructions (Phase 6C)

Detailed step-by-step assembly, inspection, and measurement instructions are in [`TEAMMATE_6C_TESTING.md`](TEAMMATE_6C_TESTING.md).

### Quick Start:
1. **Wire the circuit:**
   - Connect FSM logic ICs to Arduino pins **D2–D7** (D2=X, D3=CLK, D4=RESET_N, D5=t1, D6=t2, D7=t3).
   - Connect 5 LEDs with 220 Ω resistors to pins **D8–D12** (D8=Perc, D9=Adap, D10=Hyst, D11=Meta, D12=FSM).
2. **Flash the firmware:**
   - Open `hardware/branchlab_predictor/branchlab_predictor.ino` in Arduino IDE and upload to Arduino Uno.
   - Verify power-on LED self-test (D8 through D12 light sequentially for 120 ms).
3. **Run the hardware experiment:**
   ```bash
   # Find connected serial port
   python -m hardware.phase6a_runner --list-ports

   # Run hardware experiment at human-readable speed
   python -m hardware.phase6a_runner --port COM3 --workload alternating --length 20 --delay 0.6
   ```

---

## 8. Test Instructions

Execute pytest across the entire automated test suite:

```bash
# Run all tests
python -m pytest

# Run with verbose output and timing
python -m pytest -v
```

- When run in an environment with `g++` present, all **361 tests** execute and pass.
- In environments without `g++`, the 109 C++ mock tests are skipped cleanly, and all **252 Python tests** pass.

---

## 9. Repository Structure

```text
branch-predictor/
├── backend/
│   ├── __init__.py
│   ├── _validation.py             # Validation helpers
│   ├── adaptive.py                # Adaptive 2-level predictor
│   ├── benchmark.py               # Legacy benchmarking module
│   ├── comparison.py              # 5-predictor benchmark engine & CLI
│   ├── hysteresis.py              # Hysteresis predictor
│   ├── meta_perceptron.py         # Meta-perceptron hybrid combiner
│   ├── perceptron.py              # Perceptron branch predictor
│   ├── plots.py                   # Matplotlib chart generators
│   ├── predictors.py              # 2-bit counter & static predictors
│   ├── simulator.py               # Cycle & penalty simulator
│   ├── three_bit_fsm.py           # 3-bit FSM mathematical reference model
│   └── workloads.py               # Synthetic workload trace generators
├── docs/
│   └── LED_PLAN_FIVE_PREDICTORS.md# LED allocation design document
├── hardware/
│   ├── branchlab_predictor/
│   │   └── branchlab_predictor.ino # Arduino Uno firmware
│   ├── mock/
│   │   ├── Arduino.h              # C++ mock of Arduino API
│   │   ├── harness.cpp            # C++ harness for legacy 2-bit/perceptron
│   │   └── harness_fsm.cpp        # C++ harness with FSM IC stand-in
│   ├── __init__.py
│   ├── dashboard.py               # Terminal dashboard renderer
│   ├── hardware_experiment.py     # Hardware experiment runner & engine
│   ├── phase6a_runner.py          # Phase 6A/6B experiment CLI
│   ├── README.md                  # Hardware subsystem documentation
│   ├── serial_client.py           # PySerial communication driver
│   └── software_model.py          # Client-compatible software reference
├── results/
│   └── comparison/run_20261114_181637/ # Reference Phase 5 simulation run
├── tests/
│   ├── test_comparison.py         # Tests for benchmark engine & plots
│   ├── test_dashboard.py          # Tests for terminal dashboard
│   ├── test_firmware.py           # Mock tests for Arduino firmware
│   ├── test_firmware_fsm.py       # Mock tests for physical FSM firmware
│   ├── test_hardware_experiment.py# Tests for hardware experiment runner
│   ├── test_phase4_predictors.py  # Tests for software predictors
│   ├── test_phase6a_leds.py       # Mock tests for LEDS command & LEDs
│   ├── test_serial_client.py      # Tests for serial client protocol
│   └── test_three_bit_fsm.py      # Tests for 3-bit FSM equations
├── .gitignore                     # Git ignore rules
├── HANDOFF.md                     # Engineering handoff & phase log
├── main.py                        # Entry point for workload simulator
├── PROJECT_CONVERSATION_HANDOVER.md # Technical summary of project evolution
├── README.md                      # Primary project documentation
├── requirements.txt               # Core runtime dependencies
├── requirements-dev.txt           # Developer & test dependencies
└── TEAMMATE_6C_TESTING.md         # Phase 6C physical testing guide
```
