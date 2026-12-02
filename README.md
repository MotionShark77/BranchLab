# BranchLab: Hardware-in-the-Loop Branch Predictor & Engineering Workstation

BranchLab is an open-architecture computer engineering workstation that benchmarks, analyzes, and compares **five branch prediction mechanisms**:
1. **Perceptron Predictor:** Statistical neural branch predictor (Jiménez & Lin) with history length 8, threshold 10, and signed weights.
2. **Adaptive Two-Level Predictor:** Correlation predictor (Yeh & Patt inspired) featuring a 4-bit global history register (GHR) indexing into 16 2-bit saturating counters.
3. **Hysteresis Predictor:** Consecutive-miss filter requiring two contrary outcomes before flipping branch direction.
4. **Meta-Perceptron Predictor:** Hybrid combiner dynamically weighting predictions from Perceptron, Adaptive, and Hysteresis.
5. **Three-Bit FSM Predictor:** 4-state saturating finite-state machine implemented in 3 physical bits ($t_1, t_2, t_3$) using discrete 74HC ICs (clocked by Arduino Uno) and mirrored by an exact Python mathematical reference model (`ThreeBitFSM`).

---

## 1. Provenance Notice & Verification Status
* **Comparative Benchmarks:** All metrics produced by `backend/comparison.py` and displayed on the web `/analytics` dashboard are **software simulations**. The `three_bit_fsm` software benchmark uses the Python reference model and is explicitly marked as a software reference result.
* **Physical Hardware Telemetry:** Physical hardware measurements occur strictly when connected to an Arduino Uno with external 74HC ICs via `hardware.phase6a_runner` or the `/runner` WebSocket live experiment interface. Physical measurements are stored in `hardware/results.json` and are never substituted into software simulations.
* **Firmware & Circuit Logic:** Validated via automated PC-side C++ mock harnesses, Python test suites (**396 automated backend tests**, **14 frontend contract tests**), and hardware-in-the-loop serial drivers. Physical breadboard validation is detailed in [`TEAMMATE_6C_TESTING.md`](TEAMMATE_6C_TESTING.md).

---

## 2. System Architecture

```text
+-----------------------------------------------------------------------------------+
|                        REACT + VITE WEB FRONTEND (Port 5173)                      |
|   Dashboard | Predictor Specs | Hardware Monitor | Live Runner | Analytics        |
+-----------------------------------------------------------------------------------+
                                         |
                       HTTP REST / WebSocket (/ws/experiment)
                                         v
+-----------------------------------------------------------------------------------+
|                           FASTAPI BACKEND BRIDGE (Port 8000)                      |
|   server/app.py | hardware_manager.py | experiment_runner.py                      |
+-----------------------------------------------------------------------------------+
         |                                                 |
         v (Comparative Benchmark Engine)                  v (Live Experiment Runner)
+------------------------------------+    +------------------------+------------------------+
|   COMPARISON BENCHMARK ENGINE      |    |                                                 |
|   backend/comparison.py            |    v (Simulation Mode)                               v (Hardware Mode)
|   - 9 Workload Generators          | +--------------------------------+               +----------------------------------+
|   - Random / Reproducible Seeds    | |   SOFTWARE MODEL CLIENT        |               |   BRANCHLAB SERIAL CLIENT        |
|   - 5 Evaluated Predictors         | |   hardware/software_model.py   |               |   hardware/serial_client.py      |
|   - Dynamic Recalculation          | |   Python ThreeBitFSM Reference |               |   USB Serial (9600 baud, 8N1)    |
|   - CSV, JSON, PNG Generation      | +--------------------------------+               +----------------------------------+
|   - results/comparison/run_*       |                 |                                                 |
+------------------------------------+                 v                                                 v
                                       +--------------------------------+               +----------------------------------+
                                       |      FOUR SW PREDICTORS        |               |          ARDUINO UNO R3          |
                                       |  - Perceptron (hist=8, th=10)  |               |  Firmware: branchlab_predictor   |
                                       |  - Adaptive (4-bit GHR, 16 PHT)|               |  Option A LEDs: D8..D12          |
                                       |  - Hysteresis (2-miss flip)    |               |  FSM Pins: D2..D4 out, D5..D7 in |
                                       |  - Meta-Perceptron (Combiner)  |               +----------------------------------+
                                       +--------------------------------+                                |
                                                                                                         v
                                                                                        +----------------------------------+
                                                                                        |   EXTERNAL 74HC IC CIRCUIT       |
                                                                                        |   ICs: 2x 74HC74, 74HC08, 74HC04 |
                                                                                        |   States: 000, 100, 110, 111     |
                                                                                        +----------------------------------+
```

---

## 3. Predictor Algorithms & Hardware Specifications

### 1. Perceptron Predictor (`backend/perceptron.py`)
- **Microarchitecture:** Global history register $x \in \{-1, +1\}^8$, 9 signed 16-bit integer weights ($w_0$ bias + 8 history weights).
- **Prediction:** $\text{score} = w_0 + \sum_{i=0}^7 w_{i+1} x_i$. Predict **Taken (1)** if $\text{score} \ge 0$, else **Not Taken (0)**.
- **Training:** Updates weights on misprediction or when $|\text{score}| \le \theta$ ($\theta = 10$, $\eta = 1$).
- **Arduino Pin:** D8 (Option A LED display).

### 2. Adaptive Two-Level Predictor (`backend/adaptive.py`)
- **Microarchitecture:** 4-bit Global History Register (GHR) indexing into a Pattern History Table (PHT) of 16 2-bit saturating counters (00 to 11).
- **Initial State:** $\text{GHR} = 0000$, all counters initialized to `1` (Weakly Not Taken).
- **Prediction:** Counter MSB: Predict **Taken (1)** if counter $\ge 2$, else **Not Taken (0)**.
- **Update:** Counter saturates up on Taken ($+1$) and down on Not Taken ($-1$). GHR shifts left with actual outcome into LSB.
- **Arduino Pin:** D9 (Option A LED display).

### 3. Hysteresis Predictor (`backend/hysteresis.py`)
- **Microarchitecture:** 1-bit direction state $d \in \{0, 1\}$ and 1-bit contrary miss counter $c \in \{0, 1\}$.
- **Prediction:** Returns current direction $d$. Initial direction is Not Taken (0).
- **Update:** Matching outcome resets $c = 0$. Contradicting outcome increments $c$. When $c = 2$ consecutive contrary outcomes occur, direction flips ($d \leftarrow 1 - d$) and $c$ resets to 0.
- **Arduino Pin:** D10 (Option A LED display).

### 4. Meta-Perceptron Predictor (`backend/meta_perceptron.py`)
- **Microarchitecture:** Neural combiner weighting predictions from Perceptron, Adaptive, and Hysteresis.
- **Inputs:** $[x_0 = 1\text{ (bias)}, x_1 = P_{\text{perc}}, x_2 = P_{\text{adap}}, x_3 = P_{\text{hyst}}] \in \{-1, +1\}^4$.
- **Weights:** $[w_0, w_1, w_2, w_3]$, initialized to $[0, 1, 1, 1]$.
- **Prediction:** Taken (1) if $\sum w_i x_i \ge 0$. Weights updated via perceptron training on actual outcome.
- **Arduino Pin:** D11 (Option A LED display).

### 5. Three-Bit Saturating FSM (`backend/three_bit_fsm.py` & Physical Hardware)
- **Discrete Logic:** 4-state saturating predictor implemented in 3 physical flip-flop bits ($t_1, t_2, t_3$) using discrete 74HC ICs.
- **Prediction Output:** State bit $t_2$ (read by Arduino pin D6; drives LED D12).
- **Next-State Equations:**
  $$t_1' = X \lor t_2$$
  $$t_2' = (X \land t_1) \lor t_3 \quad (\text{Prediction} = t_2)$$
  $$t_3' = X \land t_2$$
  *(where $X$ is actual outcome driven on pin D2 before clock pulse)*.
- **Reachable States:**
  - `000` (State 0): Strongly Not Taken ($\text{Pred} = 0$)
  - `100` (State 4): Weakly Not Taken [RESET State] ($\text{Pred} = 0$)
  - `110` (State 6): Weakly Taken ($\text{Pred} = 1$)
  - `111` (State 7): Strongly Taken ($\text{Pred} = 1$)
- **Fault Handling:** Any state other than 000, 100, 110, 111 triggers a latched hardware fault (`ERROR,HW_FAULT`).

---

## 4. Hardware Pin Mapping (Option A)

### Digital Control & Discrete IC Interface (D2–D7 — Fixed)
| Pin | Direction | Signal | Connected IC Pin / Function |
|---|---|---|---|
| **D2** | Output | **X** | Actual branch outcome driven to external ICs |
| **D3** | Output | **CLK** | FSM Clock (10 µs rising edge pulse on branch update) |
| **D4** | Output | **RESET_N** | Active-low asynchronous reset pulse (100 µs pulse to reset ICs to 100) |
| **D5** | Input | **t1** | State bit 1 from flip-flop 1 Q (never driven by Arduino) |
| **D6** | Input | **t2** | State bit 2 from flip-flop 2 Q (**Prediction = t2**) |
| **D7** | Input | **t3** | State bit 3 from flip-flop 3 Q (never driven by Arduino) |

### Five Predictor LEDs (D8–D12 — Option A)
Connected via 220 Ω current-limiting resistors to ground. **LED ON = TAKEN (1), LED OFF = NOT TAKEN (0)**.
| Pin | Predictor | Source | Telemetry Mode |
|---|---|---|---|
| **D8** | **Perceptron** | Python software prediction | Software driven via `LEDS` serial command |
| **D9** | **Adaptive Two-Level** | Python software prediction | Software driven via `LEDS` serial command |
| **D10** | **Hysteresis** | Python software prediction | Software driven via `LEDS` serial command |
| **D11** | **Meta-Perceptron** | Python software prediction | Software driven via `LEDS` serial command |
| **D12** | **Three-Bit FSM** | Hardware IC pin `t2` (read from D6) | **Physical hardware measurement** |

---

## 5. Comparative Benchmark Methodology & Determinism

### Dynamic Recalibration Pipeline
When executing a comparative benchmark via CLI or the Web Analytics dashboard:
1. **Workload Generation:** 9 synthetic workloads are synthesized to the configured length (default 200 branches):
   - `always_taken`: All 1s.
   - `always_not_taken`: All 0s.
   - `alternating`: $0, 1, 0, 1, \dots$
   - `mostly_taken`: All 1s except final branch.
   - `mostly_not_taken`: All 0s except final branch.
   - `loop`: 7 Taken followed by 1 Not Taken, repeated.
   - `random`: Fair coin outcomes ($p=0.5$) generated via isolated `random.Random(seed)`.
   - `biased_random`: 90% Taken outcomes ($p=0.9$) generated via isolated `random.Random(seed + 1)`.
   - `repeating_mixed`: Repeating pattern $[1, 1, 0, 1, 0, 0]$.
2. **Fresh Predictor Evaluation:** Every predictor is constructed in its clean reset state for every workload. Predictions are read **before** updating with the actual outcome.
3. **Accuracy Calculation:**
   $$\text{accuracy} = \frac{\text{correct\_predictions}}{\text{total\_branches}} \times 100.0$$
4. **Seed Control Modes:**
   - **Random Seed Mode (Default):** Generates a fresh random integer seed per benchmark execution, producing distinct traces for `random` and `biased_random` workloads.
   - **Reproducible Mode (Fixed Seed):** Accepts an explicit integer seed. Executing with the same seed and configuration generates identical branch traces and reproduces identical accuracy scores.
5. **Persistence & Export:**
   - Saved under `results/comparison/run_YYYYMMDD_HHMMSS/` (with collision counter suffix if runs occur in the same second).
   - Generates `comparison_results.csv`, `comparison_results.json`, and optional publication-quality matplotlib charts (`overall_accuracy.png`, `workload_accuracy.png`, `misprediction_rates.png`, `workload_panels.png`).
   - Historical runs are never overwritten.

---

## 6. Installation & Quick Start

### Prerequisites
- **Python:** 3.10+ (tested through 3.14 on macOS and Linux)
- **Node.js:** 18+ and `npm`

### Step 1: Clone and Set Up Python Virtual Environment
```bash
git clone https://github.com/MotionShark77/BranchLab.git
cd branch-predictor

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
```

### Step 2: Set Up Web Frontend
```bash
cd frontend
npm install
cd ..
```

### Step 3: Launch the Services
**Terminal 1 — FastAPI Backend:**
```bash
./.venv/bin/uvicorn server.app:app --host 127.0.0.1 --port 8000
```
- API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health Check: [http://127.0.0.1:8000/api/system/health](http://127.0.0.1:8000/api/system/health)

**Terminal 2 — React Frontend:**
```bash
cd frontend
npm run dev
```
Open [http://127.0.0.1:5173](http://127.0.0.1:5173) in your browser.

---

## 7. API Endpoints & WebSocket Protocol

### REST Endpoints
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/system/health` | Health check and server status |
| `GET` | `/api/system/status` | Operational status (mode, busy flag, port, telemetry notice) |
| `GET` | `/api/hardware/ports` | Discover available USB serial devices |
| `POST` | `/api/hardware/connect` | Connect to physical Arduino Uno (baudrate 9600) |
| `POST` | `/api/hardware/simulate` | Initialize software simulation mode |
| `POST` | `/api/hardware/disconnect`| Disconnect serial session |
| `GET` | `/api/workloads/list` | List available workload profiles |
| `POST` | `/api/workloads/preview` | Preview trace sequence, branch counts, and taken ratio |
| `POST` | `/api/benchmark/run` | Execute comparative benchmark across all 5 predictors |
| `GET` | `/api/benchmark/results` | List all historical benchmark runs stored on disk |
| `GET` | `/api/benchmark/results/{run_id}` | Retrieve detailed benchmark metrics and per-branch predictions |
| `GET` | `/api/benchmark/export/{run_id}/{fmt}` | Download CSV or JSON results file |

### WebSocket Protocol (`/ws/experiment`)
Connect to `ws://127.0.0.1:8000/ws/experiment` for bidirectional real-time experiment streaming:
- **Client Commands:**
  - `{"command": "START", "workload": "loop", "length": 20, "delay": 0.4, "seed": 12345}`
  - `{"command": "PAUSE"}` / `{"command": "RESUME"}`
  - `{"command": "STEP"}` (single-step execution while paused)
  - `{"command": "STOP"}` / `{"command": "RESET"}`
  - `{"command": "SET_DELAY", "delay": 0.2}`
- **Server Events:**
  - `EXPERIMENT_INIT`: Initial state, total branches, and telemetry notice.
  - `BRANCH_STEP`: Live prediction values for all 5 predictors, outcome, correctness flags, FSM state before/after, and cumulative accuracy.
  - `EXPERIMENT_COMPLETE`: Final accuracy, branch count, and error summary.

---

## 8. CLI Experiment & Simulation Tools

Run experiments directly from the terminal without the web browser:

```bash
# 1. Five-predictor comparative benchmark with CSV/JSON/PNG export:
python -m backend.comparison --length 200 --seed 12345 --export --plots

# 2. Interactive CLI simulation:
python main.py

# 3. Phase 6A Terminal Runner (Simulation mode):
python -m hardware.phase6a_runner --simulate --workload loop --length 20 --delay 0.3

# 4. Phase 6A Terminal Runner (Hardware mode with Arduino Uno):
python -m hardware.phase6a_runner --port /dev/cu.usbmodem14101 --workload alternating --delay 0.5
```

---

## 9. Verification & Automated Testing

### Backend Test Suite (Pytest)
```bash
./.venv/bin/python -m pytest
```
**Results:** **396 passing tests** across 12 test modules:
- `tests/test_api_phase1.py`: REST endpoints, port discovery, simulation lifecycle.
- `tests/test_api_phase2.py`: Benchmark API, export routes, WebSocket streaming.
- `tests/test_benchmark_execution.py`: Unique run ID generation, secrets-based random seed freshness, fixed-seed reproducibility, dynamic recalculation, and historical persistence.
- `tests/test_comparison.py`: Comparative benchmark runner, Okabe-Ito plots, CSV/JSON serialization.
- `tests/test_three_bit_fsm.py`: FSM state transitions, 4 valid states, mathematical equations.
- `tests/test_firmware.py` & `test_firmware_fsm.py`: C++ mock harness verifying firmware against Arduino headers and IC logic.
- `tests/test_phase6a_leds.py`: Option A LED serial commands and handshake logic.
- `tests/test_phase4_predictors.py`: Perceptron, Adaptive, Hysteresis, and Meta-Perceptron unit tests.

### Frontend Test Suite & Production Build
```bash
cd frontend
npm test        # Runs Node native test runner (14 contract tests passing)
npm run build   # TypeScript type check (tsc) and Vite production bundle
```

---

## 10. Known Limitations

1. **Physical Hardware Clock Rates:** The physical 74HC FSM circuit is clocked by the Arduino Uno over serial. It operates in the human-observable range (0.1–1.0 s per branch for LED visualization) or at serial throughput speeds (~50–100 branches/s), not at gigahertz CPU pipeline rates.
2. **State Space:** The discrete logic FSM implements 4 saturating states represented in 3 flip-flop bits (000, 100, 110, 111). It is not an 8-state binary counter; invalid bit patterns trigger a hardware fault.
3. **Software Simulation Distinction:** Comparative benchmarks executed via `backend/comparison.py` evaluate all 5 predictors in Python (using `ThreeBitFSM` as reference). Real breadboard physical measurements are conducted exclusively via the hardware serial client and stored in `hardware/results.json`.
