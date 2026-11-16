# BranchLab Handoff

## Phase 7: COMPLETE (Benchmark Integrity Audit, Deterministic Benchmarking & Frontend Correction)

### What Was Done in Phase 7
1. **Benchmark Hardcoding & Data Integrity Audit:**
   - Completed end-to-end investigation of benchmark execution, workload synthesis, prediction evaluation, FastAPI route serialization, and frontend state synchronization.
   - Identified root cause of identical benchmark outputs: `seed: 12345` and `length: 200` were hardcoded in `handleRunNewBenchmark` inside `AnalyticsPage.tsx`.
   - Identified root cause of Three-Bit FSM displaying `–` and 0% on the Dashboard: backend returned key `three_bit_fsm` in benchmark `overall` summary, but frontend `PREDICTORS_INFO` keyed the model as `fsm`, causing `detail.overall[info.key]` to resolve to `undefined`.
2. **Deterministic & Random Benchmarking System:**
   - Added two seed modes:
     - **Random Seed Mode (Default):** Backend automatically generates a fresh random seed when `seed` is omitted (`None`), producing distinct random/biased branch traces on every run.
     - **Reproducible Mode (Fixed Seed):** User specifies an integer seed; executing with the same seed and configuration generates identical branch traces and reproduces identical accuracy scores.
   - Configurable branch length per workload (minimum 8, maximum 5000, default 200).
   - Display of used seed, workload count, branches per workload, and total pooled branches on all run views.
3. **Dynamic Five-Predictor Metrics & Provenance Distinction:**
   - Unified `ORDERED_PREDICTOR_KEYS` across all dashboard cards and charts: `perceptron`, `adaptive`, `hysteresis`, `meta_perceptron`, `three_bit_fsm`.
   - Bidirectional predictor key resolution via `getPredictorMeta()` and `getPredictorStats()` supporting both `three_bit_fsm` and `fsm`.
   - Reconciled Three-Bit FSM software benchmark metrics on `DashboardPage.tsx` and `AnalyticsPage.tsx` ($1416 / 1800 \to 78.7\%$ on canonical run), clearly badged as Python Reference Model (Software Simulation).
4. **Historical Benchmark Persistence & Export:**
   - Every benchmark execution creates a distinct timestamped directory `results/comparison/run_YYYYMMDD_HHMMSS/` preserving CSV, JSON, and PNG charts.
   - History entries store `run_id`, `created_at`, `seed`, `length`, `total_branches`, and full pooled accuracy metrics.
   - Selecting a historical run dynamically refreshes cards, grouped distribution charts, tabular matrix, and export links without stale state.
5. **Testing & Verification:**
   - Pytest suite expanded to **396 passing backend tests** with new module `tests/test_benchmark_execution.py`.
   - Frontend contract tests expanded to **14 passing tests** covering key aliasing, canonical ordering, telemetry isolation, chart accuracy equality, legitimate 0% handling, and missing-metric protection.
   - Frontend compiles cleanly with `tsc && vite build` in under 2 seconds.

---

## Phase 6B: COMPLETE (Project Consolidation, Repository Packaging & Phase 6C Testing Preparation)

### What Was Done in Phase 6B
1. **Repository Inspection and Cleanup:**
   - Preserved a safe snapshot backup in `.backup_phase6a/`.
   - Maintained all 5 branch predictor implementations, FSM equations, and Arduino pin maps strictly intact.
   - Identified and resolved documentation contradictions (e.g., historical references to D2–D6 for LEDs corrected to Option A D8–D12).
   - Added standard dependency manifests: `requirements.txt` (core runtime) and `requirements-dev.txt` (test/lint tools).
   - Updated `.gitignore` to prevent transient files, build archives, and local cache clutter from entering version control.
2. **Phase 6C Handover Documentation (`TEAMMATE_6C_TESTING.md`):**
   - Created a comprehensive, self-contained guide for the teammate executing physical testing.
   - Documented hardware BOM, circuit inspection checklist, power-on safety rules, Arduino upload steps, serial smoke tests, FSM transition tests, and workload execution procedures.
   - Provided expected results, troubleshooting tables, and a markdown template for recording physical measurements.
3. **Project Technical History (`PROJECT_CONVERSATION_HANDOVER.md`):**
   - Synthesized the complete architectural evolution from Phase 1 through Phase 6B, detailing motivation, mathematical specifications, FSM state encodings, serial protocols, and verification levels.
4. **Software & Firmware Validation:**
   - Full test suite verified: **361 total tests** collected.
   - 252 tests pass in Python environment; 109 mock tests pass in environments equipped with `g++` (0 failures).
   - Validated terminal dashboard output and simulation runs via `hardware.phase6a_runner`.
5. **Clean Repository Archive:**
   - Packaged the complete Phase 6B project as `branchlab_phase6B.zip`.

### Verification Levels
- **Level A (Software verified in Python):** All software predictors, FSM reference model, workloads, serial client parser, dashboard, and CLI runner pass 100% of automated unit and integration tests.
- **Level B (Mock-tested against Arduino API & stand-in ICs):** Arduino sketch compiled with C++ against mock Arduino header and stand-in 74HC ICs; protocol, error handling, single-clock edges, and LED pin logic verified.
- **Level C (Physical hardware validation):** **PENDING (Phase 6C)**. No physical hardware measurements have been made or claimed.

### Outstanding Work (Assigned to Phase 6C)
- Breadboard assembly and physical wiring check of 2× 74HC74, 1× 74HC08, 1× 74HC04, and 5 LEDs.
- Electrical verification of supply voltage (5.0 V) and signal integrity (CLK, RESET_N).
- Upload firmware via Arduino IDE to physical Arduino Uno.
- Execute hardware-in-the-loop runs on real branch traces; capture JSON output files.
- Return photos, video snippet, and completed results log per `TEAMMATE_6C_TESTING.md`.

---

## Phase 6A: COMPLETE (Option A Five-Predictor LED Display; mock-tested, NOT physically validated)

### What was built / modified
- **`hardware/branchlab_predictor/branchlab_predictor.ino`**:
  - Implemented **Option A** five-predictor LED display reusing pins **D8–D12**:
    - D8: Perceptron prediction (LED ON = TAKEN, OFF = NOT TAKEN)
    - D9: Adaptive prediction
    - D10: Hysteresis prediction
    - D11: Meta-Perceptron prediction
    - D12: Three-bit FSM prediction (**read directly from physical IC pin D6 / t2**)
  - Preserved external FSM pins **D2–D7** strictly untouched (D2=X, D3=CLK, D4=RESET_N, D5=t1, D6=t2, D7=t3).
  - Added serial command `LEDS,<p>,<a>,<h>,<m>`:
    - Validates binary inputs; handles malformed commands (e.g. sending `LEDS` without arguments returns `ERROR,INVALID_LED_VALUES`).
    - Reads physical FSM pins (`t1`, `t2`, `t3`) without clocking; latches `fsmStateBefore`.
    - Drives D8..D11 from software values; drives D12 from physical `t2` reading.
    - Replies `LEDS_OK,FSM_PRED,<t2>,FSM_STATE,<state>` and establishes prediction handshake for subsequent `UPDATE,<actual>`.
  - Disassociated LED toggling from legacy `PREDICT` and `UPDATE` commands (only `LEDS` command drives prediction LEDs).
- **`hardware/mock/Arduino.h`**:
  - Enhanced mock `String` class with standard Arduino methods: `indexOf(char)`, `indexOf(char, unsigned int)`, and `substring(unsigned int, unsigned int)`.
- **`hardware/mock/harness.cpp`**:
  - Updated pin order documentation to match Option A (`D12..D8`).
- **`hardware/serial_client.py`**:
  - Added `BranchLabSerialClient.leds(perceptron, adaptive, hysteresis, meta)` method: sends `LEDS` command, parses response, returns `{"fsm_pred": 0|1, "fsm_state": int}`.
- **`hardware/software_model.py`**:
  - Added `SoftwareModelClient.leds(perceptron, adaptive, hysteresis, meta)` method: mirrors the hardware client for `--simulate`.
- **`hardware/hardware_experiment.py`**:
  - Added `run_phase6a_experiment(client, outcomes, delay)`: orchestrates the exact prediction-before-update sequence across all 5 predictors, recording per-branch predictions and aggregate accuracy.
- **`hardware/dashboard.py`** (new):
  - Pure Python stdlib terminal dashboard rendering current branch outcome, predictions from all 5 predictors (with `[SW]` vs `[HW]` indicator tags), physical FSM state (`t1t2t3`), accuracy progress bars, and overall accuracy.
- **`hardware/phase6a_runner.py`** (new):
  - CLI runner for Phase 6A experiments with live/summary dashboard (`--port`, `--simulate`, `--workload`, `--delay`, `--output`, `--no-dashboard`).
- **Tests**:
  - `tests/test_firmware.py`: updated `test_firmware_matches_backend_and_leds` to reflect Option A LED semantics.
  - `tests/test_firmware_fsm.py`: updated `test_led_outputs_in_fsm_mode`.
  - `tests/test_phase6a_leds.py` (new): 19 comprehensive mock tests for `LEDS` protocol, pin assignments, clock count, error paths, and full branch sequences.
  - `tests/test_serial_client.py`: added 8 tests for `client.leds()`.
  - `tests/test_hardware_experiment.py`: added 6 tests for `run_phase6a_experiment()`.
  - `tests/test_dashboard.py` (new): 6 unit tests for terminal dashboard rendering.
- **Documentation**:
  - Updated `README.md`, `hardware/README.md`, `docs/LED_PLAN_FIVE_PREDICTORS.md`, `HANDOFF.md`.

---

## Phase 5: COMPLETE (software benchmarking only; hardware untouched, NOT physically validated)

### What was built
- `backend/comparison.py`: five-predictor benchmark + CLI + CSV/JSON export (reuses `hardware.software_model.make_predictor` and the existing workload generators; does not duplicate predictors).
- `backend/plots.py`: four PNG charts (overall accuracy bar, grouped accuracy by workload, grouped misprediction rate, per-workload panels). matplotlib (already a listed dependency), Okabe-Ito colours, 0-100% axes, FSM bars hatched and labelled "software model", footnote on every chart.
- `backend/workloads.py` (additive): `always_taken`, `always_not_taken`, `mostly_taken`, `random_workload(length, seed, p)` (private `random.Random`), `repeating_pattern_workload`.
- `docs/LED_PLAN_FIVE_PREDICTORS.md`: five-LED allocation proposal.
- `tests/test_comparison.py`: 41 tests.
- A real sample run (software simulation) is stored in `results/comparison/run_20261114_181637/` (CSV, JSON, 4 PNG).
- `README.md` and this file updated.
Not modified: predictor algorithms, firmware, pins, serial protocol, `hardware/*`, existing tests, `backend/benchmark.py`, `main.py`.

---

## Phase 4: COMPLETE (software only; hardware untouched)

### Algorithm definitions used (user-approved)
- **Adaptive** (`backend/adaptive.py`): global-history two-level predictor. 4-bit GHR (init 0000, newest outcome in bit 0), PHT of 16 two-bit saturating counters (init 1), prediction = counter MSB. Update: counter selected by the current history, then shift outcome into GHR. Documented as "inspired by Yeh and Patt", not a full reproduction.
- **Hysteresis** (`backend/hysteresis.py`): custom consecutive-miss predictor. Initial prediction NT, N=2; matching outcome resets contrary count; 2 consecutive contrary outcomes flip and reset count. Not a 2-bit counter.
- **Meta-Perceptron** (`backend/meta_perceptron.py`): inputs [bias, Perceptron, Adaptive, Hysteresis] mapped to +1/-1. Initial weights [0, 1, 1, 1] (bias 0, base predictors 1; changed after review from all-zero); threshold 10, learning rate 1 (PerceptronPredictor defaults/convention: Taken if score >= 0; train if wrong or abs(score) <= threshold; no weight clipping). Order per branch: read 3 base predictions -> meta prediction -> record (`last_inputs`, `last_prediction`) -> train meta -> update 3 bases. Owns its own base instances. TwoBit/ThreeBitFSM are not inputs.
- Initial meta score is -1 (Perceptron T, Adaptive N, Hysteresis N), so the first meta prediction is Not Taken; no zero-score tie.

---

## Phase 3: COMPLETE (firmware + mock tests only; NOT verified on hardware)

### Verification levels
- **A. Software verified** (Python): ThreeBitFSM model, runner/client parsing, protocol parsing of the new reply fields.
- **B. Mock-tested** (sketch compiled with g++ against a mock Arduino + a stand-in circuit in `hardware/mock/harness_fsm.cpp`): pin directions and start-up order, reset pulse, one clock edge per UPDATE, X set before the edge, t1/t2/t3 read-back, prediction = t2, serial replies, error handling, fault latching.
- **C. NOT physically verified**: everything electrical. Netlist correctness, reset-to-100, 74HC74 timing margins, noise/floating inputs, LED wiring.
