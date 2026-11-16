# BranchLab: Project Conversation & Technical Handover Summary

This document captures the historical context, key architectural decisions, design rationale, and phase progression of **BranchLab** for team members, maintainers, and reviewers.

---

## 1. Project Motivation & Scope

Branch prediction is fundamental to modern pipelined microprocessors, amortizing branch penalty cycles by predicting whether conditional control-flow instructions are Taken or Not Taken.

**BranchLab** was conceived to explore and compare branch prediction across multiple paradigms:
1. Dynamic software-based statistical prediction algorithms.
2. Hardware-in-the-loop validation using a discrete digital logic finite state machine (FSM) constructed with real 74HC integrated circuits.
3. Visual, physical state representation using LED arrays driven by an Arduino Uno microcontroller.

---

## 2. System Architecture

```
+-----------------------------------------------------------------------------------+
|                                  HOST PC (Python)                                 |
|                                                                                   |
|  [ Workload Generators ] ---> [ Four Software Predictor Models ]                  |
|  - loop                       - Perceptron (history=8, threshold=10)             |
|  - alternating                - Adaptive (Yeh-Patt inspired, 4-bit GHR, 16 PHTs) |
|  - mostly_not_taken           - Hysteresis (direction + 2-miss threshold)        |
|  - nested_loop                - Meta-Perceptron (learned combiner)               |
|  - random / biased                                                                |
|                                                                                   |
|  [ ThreeBitFSM Software Model ] <---> [ Python Benchmark & Dashboard ]           |
|  (Exact mathematical reference)        (CLI, CSV/JSON export, live visual table)  |
|                                                     |                             |
|                                                     | USB Serial (9600 baud)      |
+-----------------------------------------------------|-----------------------------+
                                                      |
                                                      v
+-----------------------------------------------------------------------------------+
|                                   ARDUINO UNO R3                                  |
|                                                                                   |
|   Firmware: branchlab_predictor.ino                                               |
|   - Protocol Parser: PING, RESET, LEDS, UPDATE, PREDICT, STATUS                   |
|   - Option A Five-LED Display:                                                    |
|       D8 (Perceptron), D9 (Adaptive), D10 (Hysteresis), D11 (Meta), D12 (FSM)     |
|   - FSM Circuit Controller:                                                       |
|       Outputs: D2 (X outcome), D3 (CLK pulse), D4 (RESET_N pulse)                 |
|       Inputs:  D5 (t1), D6 (t2 = PREDICTION), D7 (t3)                             |
+-----------------------------------------------------------------------------------+
                                                      |
                                                      v
+-----------------------------------------------------------------------------------+
|                        EXTERNAL PHYSICAL IC CIRCUIT (Breadboard)                  |
|                                                                                   |
|   Components:                                                                     |
|   - 2 x 74HC74 Dual D Flip-Flops                                                  |
|   - 1 x 74HC08 Quad 2-Input AND Gates                                             |
|   - 1 x 74HC04 Hex Inverter                                                       |
|                                                                                   |
|   Next-State Logic:                                                               |
|     t1' = X OR t2                                                                 |
|     t2' = (X AND t1) OR t3                                                        |
|     t3' = X AND t2                                                                |
|                                                                                   |
|   Reachable States:                                                               |
|     000 (Strongly NT), 100 (Weakly NT / RESET), 110 (Weakly T), 111 (Strongly T)  |
+-----------------------------------------------------------------------------------+
```

---

## 3. Predictor Definitions & Specifications

1. **Perceptron Predictor (`backend/perceptron.py`):**
   - Implements a simplified Jimenez and Lin perceptron predictor.
   - History length: $h = 8$ outcomes (mapped to $+1$ for Taken, $-1$ for Not Taken).
   - Weights: 9 signed 16-bit integers ($w_0$ bias + 8 history weights).
   - Prediction: Taken if $\text{score} = w_0 + \sum_{i=0}^7 w_{i+1} x_i \ge 0$.
   - Training rule: Train if prediction mispredicts or $|\text{score}| \le \text{threshold}$ (10). Learning rate $\eta = 1$.
2. **Adaptive Predictor (`backend/adaptive.py`):**
   - Two-level adaptive branch predictor inspired by Yeh & Patt.
   - 4-bit Global History Register (GHR), initialized to `0000`.
   - Pattern History Table (PHT) of 16 2-bit saturating counters, initialized to `1` (Weakly Not Taken).
   - Prediction: MSB of counter indexed by GHR. Counter updated with actual outcome; GHR shifted left with new outcome in bit 0.
3. **Hysteresis Predictor (`backend/hysteresis.py`):**
   - Consecutive-miss counter design.
   - State: current direction (0 = Not Taken, 1 = Taken) and contrary miss counter $c \in \{0, 1\}$.
   - When branch outcome matches direction: contrary counter resets to 0.
   - When branch outcome contradicts direction: contrary counter increments; on 2 consecutive misses, direction flips and contrary counter resets.
4. **Meta-Perceptron Predictor (`backend/meta_perceptron.py`):**
   - Hybrid combiner running an internal Perceptron over base predictions from Perceptron, Adaptive, and Hysteresis.
   - Inputs: $[\text{bias}=1, \text{pred}_{\text{perc}}, \text{pred}_{\text{adap}}, \text{pred}_{\text{hyst}}]$ mapped to $\pm 1$.
   - Initial weights: $[0, 1, 1, 1]$ ensuring deterministic tie-breaking.
5. **Physical Three-Bit FSM Predictor (`backend/three_bit_fsm.py` & Hardware):**
   - 4-state saturating machine represented with 3 physical flip-flop bits ($t_1, t_2, t_3$).
   - Prediction bit is $t_2$. Reset state is $100$.
   - Valid state encodings: `000` (0), `100` (4), `110` (6), `111` (7).

---

## 4. Key Architectural Decisions Through the Phases

### Phase 1–3: Initial Core & FSM Hardware Integration
- **Fixed FSM Pin Assignments:** D2 (X out), D3 (CLK out), D4 (RESET_N out), D5 (t1 in), D6 (t2 in), D7 (t3 in). Fixed by the circuit hardware layout; never modified.
- **Circuit Ownership:** The Arduino never simulates the FSM state. The state transitions occur strictly in the 74HC ICs. The Arduino only provides digital clocking, outcome driving, and pin sampling.
- **Fault Latching:** Any read of invalid states (`001`, `010`, `011`, `101`) or unstable bouncing between reads latches `ERROR,HW_FAULT`, blocking subsequent operations until a successful `RESET,THREE_BIT_FSM` occurs.

### Phase 4: Software Predictors
- Implemented Adaptive, Hysteresis, and Meta-Perceptron predictors in Python.
- Designed `observable_state()` in `hardware/software_model.py` to allow uniform telemetry across software and hardware models.

### Phase 5: Comparative Benchmarking
- Unified comparative benchmarking tool (`backend/comparison.py`) with standard workload traces, CSV/JSON export, and publication-ready matplotlib charts.
- Proposed LED allocation options to resolve pin conflicts.

### Phase 6A: Five-Predictor LED Integration (Option A)
- **Option A Chosen:** Reuses existing pins **D8–D12** to represent all five predictors:
  - D8: Perceptron
  - D9: Adaptive
  - D10: Hysteresis
  - D11: Meta-Perceptron
  - D12: Three-Bit FSM (physical read from pin D6 / $t_2$)
- **Handshake Sequence (`LEDS` -> `UPDATE`):**
  - Python sends `LEDS,<p>,<a>,<h>,<m>`.
  - Arduino reads $t_2$, drives all 5 LEDs, and responds `LEDS_OK,FSM_PRED,<pred>,FSM_STATE,<state>`.
  - Python records all 5 predictions, then sends `UPDATE,<actual>`.
  - Arduino clocks the external ICs, and updates state.
- **Terminal Dashboard (`hardware/dashboard.py`):** Visualizes real-time branch evaluation and accuracy without external UI dependencies.

### Phase 7: Benchmark Integrity Audit, Deterministic Benchmarking & Frontend Correction
- **Hardcoding Elimination:** Audited end-to-end benchmark pipeline. Discovered and eliminated hardcoded `seed: 12345` from `handleRunNewBenchmark()` on the frontend.
- **Dual Seed Modes:** Implemented Random Seed Mode (automatic unique random seed generation) and Reproducible Mode (fixed user-specified seed) in backend schema and frontend controls.
- **Key Normalization (`three_bit_fsm` & `fsm`):** Resolved key collision where backend benchmark returned `three_bit_fsm` but frontend typed `fsm`, causing `--` and 0% accuracy display for Three-Bit FSM on the Dashboard.
- **Consistent Five-Predictor Views:** Guaranteed canonical predictor ordering and dynamic recalculation across accuracy cards, workload performance distribution charts, tabular matrix, and export routes.
- **Historical Run Preservation:** Ensured every execution saves non-colliding results under `results/comparison/run_*` with seed and pooled branch tracking.

---

## 5. Software & Firmware Verification Status

- **Complete Test Suite:** **396 automated backend tests** and **14 frontend contract tests** passing with zero failures:
  - **361 Core Tests:** Predictor math, serial protocol drivers, FSM logic, C++ mock firmware tests.
  - **11 Phase 1 API Tests:** REST endpoints, port discovery, simulation lifecycle.
  - **15 Phase 2 API Tests:** Benchmark API, CSV/JSON export, WebSocket streaming.
  - **9 Phase 7 Benchmark Execution Tests:** Seed modes, determinism, reproducibility, unique IDs, historical persistence, secrets-based random seeds, and stale state elimination.
  - **14 Frontend Contract Tests:** Pin allocations, operating modes, telemetry isolation, key resolution, canonical ordering, exact chart accuracy mapping, legitimate 0% handling, and missing-value protection.

---

## 6. Project Phase Progression

| Phase | Responsibility | Status |
|---|---|---|
| **Phase 6A** | Firmware LED implementation, serial protocol, test additions, mock tests | **COMPLETE** |
| **Phase 6B** | Project cleanup, documentation consolidation, repository preparation, handover packaging | **COMPLETE** |
| **Phase 6C** | Physical breadboard wiring, instrumented verification, oscilloscope timing check, real hardware data collection | **PENDING (Assigned to Hardware Teammate)** |
| **Phase 7** | Benchmark hardcoding audit, deterministic/random seed controls, frontend key reconciliation, test expansion | **COMPLETE** |

See `TEAMMATE_6C_TESTING.md` for the step-by-step physical validation instructions and deliverable requirements.
