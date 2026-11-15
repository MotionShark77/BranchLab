# BranchLab: Hardware-in-the-Loop Branch Predictor & Engineering Workstation

BranchLab is a computer architecture and digital logic engineering project that benchmarks and compares **five branch prediction mechanisms**:
- **Four dynamic software predictors** written in Python (Perceptron, Adaptive, Hysteresis, and Meta-Perceptron).
- **One physical hardware predictor** implemented as a discrete 3-bit finite-state machine (FSM) using 74HC-series digital logic ICs and driven via an Arduino Uno.
- A **Python reference model** of the FSM (`ThreeBitFSM`) providing ground truth for software verification and hardware comparison.
- An **Option A five-LED display** on the Arduino (D8–D12) visualizing real-time predictions directly on physical hardware.
- A **Modern Web Dashboard** built with FastAPI, React, Vite, TypeScript, and Tailwind CSS with live WebSocket telemetry, digital logic analyzer visualizations, and comparative benchmark analytics.

> **Verification Status:** All benchmark numbers and performance plots in the repository are software simulations. The Arduino firmware and FSM digital logic have been verified through automated PC mock harnesses and unit test suites. Physical validation on real breadboard hardware is specified for **Phase 6C** (see [`TEAMMATE_6C_TESTING.md`](TEAMMATE_6C_TESTING.md)).

---

## 1. Features

- **Five Predictor Implementations:**
  1. *Perceptron Predictor:* History length 8, threshold 10, signed weights.
  2. *Adaptive Predictor:* Two-level predictor with a 4-bit global history register and 16 2-bit saturating counters.
  3. *Hysteresis Predictor:* Consecutive-miss counter design with direction flipping.
  4. *Meta-Perceptron Predictor:* Hybrid combiner dynamically weighting base predictions.
  5. *Three-Bit FSM Predictor:* 4-state saturating FSM implemented in 3 physical bits ($t_1, t_2, t_3$) with next-state logic in external 74HC ICs.
- **Hardware-in-the-Loop Coordination:** Python orchestrates workload generation, sends predictions via serial to Arduino, triggers hardware clock pulses on branch resolution, and verifies output branch-by-branch.
- **Web Engineering Dashboard:** Dark technical workstation UI featuring real-time WebSocket experiment streaming, photorealistic Option A virtual LEDs, dynamic FSM state transition highlighting, and interactive Recharts.
- **Dual Operating Modes:**
  - *Simulation Mode:* Safe software emulation via `SoftwareModelClient` (no hardware required; all telemetry clearly badged as simulated).
  - *Hardware Mode:* Direct USB serial communication with Arduino Uno via `BranchLabSerialClient`.
- **Pure-Python Terminal Dashboard:** Lightweight terminal UI displaying live per-branch predictions, actual outcomes, and FSM state bits.
- **Comparative Benchmarking Engine:** Unified runner (`backend/comparison.py`) producing CSV tables, JSON raw trace logs, and publication-quality matplotlib charts.
- **Robust Mock Testing Framework:** C++ mock harness allowing PC-side compilation and automated verification of Arduino firmware, serial protocol, error handling, and pin directions without physical hardware attached.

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
                                         |
                +------------------------+------------------------+
                |                                                 |
                v (Simulation Mode)                               v (Hardware Mode)
+--------------------------------+               +----------------------------------+
|   SOFTWARE MODEL CLIENT        |               |   BRANCHLAB SERIAL CLIENT        |
|   hardware/software_model.py   |               |   hardware/serial_client.py      |
|   Python ThreeBitFSM Reference |               |   USB Serial (9600 baud, 8N1)    |
+--------------------------------+               +----------------------------------+
                |                                                 |
                v                                                 v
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

## 3. Predictor Specifications & Hardware Mapping

### Option A Physical Pin & Virtual LED Allocation

| Pin | Type | Predictor | Source | Logic Level |
|---|---|---|---|---|
| **D8** | Output | **Perceptron** | Software prediction (via `LEDS` cmd) | **ON = TAKEN (1)** / **OFF = NOT TAKEN (0)** |
| **D9** | Output | **Adaptive Two-Level** | Software prediction (via `LEDS` cmd) | **ON = TAKEN (1)** / **OFF = NOT TAKEN (0)** |
| **D10** | Output | **Hysteresis** | Software prediction (via `LEDS` cmd) | **ON = TAKEN (1)** / **OFF = NOT TAKEN (0)** |
| **D11** | Output | **Meta-Perceptron** | Software prediction (via `LEDS` cmd) | **ON = TAKEN (1)** / **OFF = NOT TAKEN (0)** |
| **D12** | Output | **Three-Bit FSM** | Hardware bit **`t2`** read from IC pin **D6** | **ON = TAKEN (1)** / **OFF = NOT TAKEN (0)** |

### Discrete IC Pin Bus (Circuit Schematic)
- **D2 (Output):** Actual Outcome $X$ (Driven before clock pulse)
- **D3 (Output):** Clock $\text{CLK}$ (10 µs rising edge pulse)
- **D4 (Output):** Reset $\overline{\text{RESET}}$ (100 µs active-low pulse)
- **D5 (Input):** State Bit $t_1$
- **D6 (Input):** State Bit $t_2$ (**FSM Prediction Output** $\to$ drives LED **D12**)
- **D7 (Input):** State Bit $t_3$

---

## 4. Software & Hardware Requirements

### Software
- **Python:** 3.10+ (tested through 3.14 on macOS and Linux)
- **Node.js:** 18+ and `npm` (for the web frontend)
- **Core Python Dependencies:** `fastapi`, `uvicorn`, `httpx`, `numpy`, `matplotlib`, `pandas`, `pyserial` (see [`requirements.txt`](requirements.txt))
- **Development/Test Dependencies:** `pytest`, `pytest-cov`, `ruff` (see [`requirements-dev.txt`](requirements-dev.txt))
- **C++ Compiler (Optional for mock tests):** `clang++` (macOS Xcode Command Line Tools) or `g++` (GCC)
- **Arduino Toolchain (For flashing):** Arduino IDE 1.8+ or Arduino CLI

### Hardware (For Physical Testing Phase 6C)
- 1 × Arduino Uno R3 (ATmega328P) with USB cable
- 2 × 74HC74 Dual D-type positive-edge-triggered flip-flops
- 1 × 74HC08 Quad 2-input AND gates
- 1 × 74HC04 Hex inverters
- 5 × LEDs (5 mm, standard) with 220 Ω resistors
- 2 × 10 kΩ resistors (pull-up / pull-down)
- 4 × 0.1 µF ceramic bypass capacitors
- Solderless breadboard and jumper wires

---

## 5. Installation & Setup

### A. macOS & Linux Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/branch-predictor.git
   cd branch-predictor
   ```

2. **Set up Python Virtual Environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements-dev.txt
   ```

3. **Set up Web Frontend Dependencies:**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

### B. Windows Setup (PowerShell)

1. **Virtual Environment & Dependencies:**
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install --upgrade pip
   pip install -r requirements-dev.txt
   ```

2. **Frontend Dependencies:**
   ```powershell
   cd frontend
   npm install
   cd ..
   ```

---

## 6. Running the Web Engineering Dashboard

The modern web application runs with a FastAPI backend bridge and a React Vite frontend.

### Step 1: Start the Backend Server
In your first terminal (with the virtual environment activated):
```bash
./.venv/bin/uvicorn server.app:app --host 127.0.0.1 --port 8000
```
- Interactive OpenAPI / Swagger Documentation: **`http://127.0.0.1:8000/docs`**
- System Health Check: **`http://127.0.0.1:8000/api/system/health`**

### Step 2: Start the Frontend Application
In a second terminal:
```bash
cd frontend
npm run dev
```
Open **`http://127.0.0.1:5173`** in your browser.

### Step 3: Operating Modes & Recommended Demo Flow
1. **Simulation Mode (No Arduino Required):**
   - Navigate to `/hardware` and click **"Initialize Simulation"**.
   - Navigate to `/runner`, select a workload (e.g. `Loop` or `Alternating`), set length to `20`, and click **"Start Experiment"**.
   - Watch the live WebSocket branch updates, Option A virtual LEDs, and FSM state node transitions.
2. **Hardware Mode (With Physical Arduino Uno):**
   - Connect Arduino Uno via USB.
   - Navigate to `/hardware`, select the discovered port (`/dev/cu.usbmodem*` or `COM*`), and click **"Connect Hardware"**.
   - Telemetry automatically switches to live physical measurements.

---

## 7. CLI & Terminal Simulation Instructions

You can also run all experiments directly from the command line without the web server.

### A. Run the Interactive Workload Simulator
```bash
python main.py
```

### B. Run the Comparative Benchmark Engine
```bash
# Run all five predictors across all synthetic workloads
python -m backend.comparison

# Export benchmark results to CSV, JSON, and PNG charts:
python -m backend.comparison --export --plots --output-dir results/my_benchmark_run
```

### C. Run the Terminal Live Dashboard
```bash
# Simulate Phase 6A execution with pure-Python terminal UI
python -m hardware.phase6a_runner --simulate --workload loop --length 20 --delay 0.3
```

---

## 8. Physical Hardware Instructions (Phase 6C)

Detailed step-by-step assembly, inspection, and measurement instructions are in [`TEAMMATE_6C_TESTING.md`](TEAMMATE_6C_TESTING.md).

1. **Wire the circuit:**
   - Connect FSM logic ICs to Arduino pins **D2–D7** (D2=X, D3=CLK, D4=RESET_N, D5=t1, D6=t2, D7=t3).
   - Connect 5 LEDs with 220 Ω resistors to pins **D8–D12** (D8=Perc, D9=Adap, D10=Hyst, D11=Meta, D12=FSM).
2. **Flash the firmware:**
   - Open `hardware/branchlab_predictor/branchlab_predictor.ino` in Arduino IDE and upload to Arduino Uno.
   - Verify power-on LED self-test (D8 through D12 light sequentially for 120 ms).
3. **Execute Hardware CLI Runner:**
   ```bash
   python -m hardware.phase6a_runner --port /dev/cu.usbmodem14101 --workload loop --length 20 --delay 0.5
   ```

---

## 9. Automated Testing

Execute pytest across the full test suite (383 automated tests):

```bash
# Run all 383 unit, integration, and API tests
./.venv/bin/python -m pytest

# Run with verbose output
./.venv/bin/python -m pytest -v
```

### Test Suite Composition:
- **361 Core Hardware & Predictor Tests:** Comprehensive verification of mathematical predictor algorithms, serial protocol drivers, FSM logic, and C++ mock harnesses.
- **11 Phase 1 API Tests (`tests/test_api_phase1.py`):** System status, health, hardware port discovery, workload previews, and simulation mode session handling.
- **11 Phase 2 Benchmark & Streaming Tests (`tests/test_api_phase2.py`):** Benchmark execution, result retrieval, CSV/JSON export endpoints, and bidirectional WebSocket streaming lifecycle.

### Frontend Production Build:
```bash
cd frontend && npm run build
```
Type checks via `tsc` and compiles the production bundle in under 2 seconds with zero warnings.

---

## 10. Repository Structure

```text
branch-predictor/
├── backend/                       # Core predictor algorithms & benchmarking
│   ├── adaptive.py                # 2-level adaptive predictor
│   ├── benchmark.py               # Benchmarking module
│   ├── comparison.py              # 5-predictor benchmark engine & CLI
│   ├── hysteresis.py              # Hysteresis counter predictor
│   ├── meta_perceptron.py         # Meta-perceptron hybrid combiner
│   ├── perceptron.py              # Perceptron neural predictor
│   ├── plots.py                   # Matplotlib chart generators
│   ├── predictors.py              # 2-bit counter & static predictors
│   ├── simulator.py               # Cycle & penalty simulator
│   ├── three_bit_fsm.py           # 3-bit FSM mathematical reference model
│   └── workloads.py               # Workload trace generators
├── frontend/                      # Modern React + Vite + TypeScript web interface
│   ├── src/
│   │   ├── components/            # UI components (LED array, FSM node, cards)
│   │   ├── context/               # BackendContext state & polling
│   │   ├── pages/                 # Dashboard, Predictors, Hardware, Runner, Analytics
│   │   ├── services/              # Axios REST client & WebSocket manager
│   │   └── types/                 # TypeScript API & schema definitions
│   ├── package.json               # Frontend dependencies (React 18, Recharts, Tailwind)
│   ├── tailwind.config.js         # Obsidian dark technical design theme
│   └── vite.config.ts             # Reverse proxy configuration & code splitting
├── hardware/                      # Arduino firmware & serial abstraction
│   ├── branchlab_predictor/
│   │   └── branchlab_predictor.ino# Arduino Uno firmware (9600 baud, Option A LEDs)
│   ├── mock/                      # C++ mock harnesses for PC-side firmware verification
│   ├── dashboard.py               # Terminal dashboard renderer
│   ├── hardware_experiment.py     # Hardware experiment runner & engine
│   ├── phase6a_runner.py          # Phase 6A/6B experiment CLI
│   ├── serial_client.py           # PySerial communication driver
│   └── software_model.py          # Software reference client (SoftwareModelClient)
├── results/
│   └── comparison/run_20261114_181637/ # Canonical Phase 5 benchmark results
├── server/                        # FastAPI REST API & WebSocket bridge
│   ├── routes/                    # API route handlers (system, hardware, benchmark, ws)
│   ├── app.py                     # FastAPI application & lifespan management
│   ├── experiment_runner.py       # Live experiment controller & stepping loop
│   ├── hardware_manager.py        # Mode switching & async serial synchronization
│   └── schemas.py                 # Pydantic schemas matching backend contracts
├── tests/                         # Complete test suite (383 automated tests)
│   ├── test_api_phase1.py         # Phase 1 REST API tests
│   ├── test_api_phase2.py         # Phase 2 Benchmark & WebSocket streaming tests
│   └── ...                        # 361 core predictor and hardware tests
├── .gitignore                     # Repository ignore rules
├── HANDOFF.md                     # Engineering handoff log
├── README.md                      # Primary project documentation
├── requirements.txt               # Production Python dependencies
├── requirements-dev.txt           # Developer & test dependencies
└── TEAMMATE_6C_TESTING.md         # Phase 6C physical testing guide
```
