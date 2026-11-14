# Five-Predictor LED Allocation: Option A (Implemented in Phase 6A)

**Status:** Implemented in firmware and verified in Phase 6A/6B via automated mock environment. Physical breadboard validation remains **pending confirmation (Phase 6C)**.

## 1. Pin Map

| Arduino Pin | Role / Predictor | Signal Type | LED Meaning |
|---|---|---|---|
| D0 / D1 | USB Serial (9600 baud) | Communication | Host communication |
| D2 | FSM X (out) | Physical FSM input | Actual branch outcome to circuit |
| D3 | FSM CLK (out) | Physical FSM clock | Rising edge generated on UPDATE |
| D4 | FSM RESET_N (out) | Physical FSM reset | Active-low pulse generated on RESET |
| D5 | FSM t1 (in) | Physical FSM state bit 1 | Read only, never driven |
| D6 | FSM t2 (in) | Physical FSM state bit 2 | **FSM Prediction = t2** |
| D7 | FSM t3 (in) | Physical FSM state bit 3 | Read only, never driven |
| D8 | **LED 1: Perceptron** | Output | ON = TAKEN, OFF = NOT TAKEN |
| D9 | **LED 2: Adaptive** | Output | ON = TAKEN, OFF = NOT TAKEN |
| D10 | **LED 3: Hysteresis** | Output | ON = TAKEN, OFF = NOT TAKEN |
| D11 | **LED 4: Meta-Perceptron** | Output | ON = TAKEN, OFF = NOT TAKEN |
| D12 | **LED 5: Three-bit FSM** | Output | ON = TAKEN, OFF = NOT TAKEN |
| D13 | Onboard LED | System | Avoided |
| A0–A5 | Analog / GPIO | Unused | Free |

## 2. Option A Implementation

- **Reuses existing pins D8–D12** for the five predictors without requiring additional physical LEDs.
- **D12 (FSM LED):** Driven directly from the value read from physical IC output **t2 (D6)** by the Arduino. It is **not** a value computed in Python.
- **D8–D11:** Driven by the values sent from Python via the serial `LEDS` command.
- Diagnostic indicators previously shown on LEDs (actual outcome, miss flag, counter state bits) have been moved to the Python terminal dashboard (`hardware/dashboard.py`).

## 3. Serial Protocol for LEDs

The `LEDS` command implements the prediction handshake:
```
PC  -> Arduino:  LEDS,<p>,<a>,<h>,<m>
Arduino -> PC:   LEDS_OK,FSM_PRED,<t2>,FSM_STATE,<state>
```
Where:
- `<p>`, `<a>`, `<h>`, `<m>` are binary values (0 or 1) for Perceptron, Adaptive, Hysteresis, and Meta-Perceptron.
- Arduino sets D8=`<p>`, D9=`<a>`, D10=`<h>`, D11=`<m>`.
- Arduino reads `t1, t2, t3` from pins D5, D6, D7; sets D12=`t2`.
- Arduino replies with `LEDS_OK,FSM_PRED,<t2>,FSM_STATE,<state>`.
- `predictionPending` is set to true, latching `fsmStateBefore` so that `UPDATE,<actual>` can follow.

## 4. Pending Physical Breadboard Checks (Phase 6C)
- Confirm physical LEDs on breadboard are wired to D8–D12 through 220 Ω current-limiting resistors to GND.
- Ensure no pin conflicts exist between LED lines (D8–D12) and external FSM circuit lines (D2–D7).
- Follow the detailed testing procedure in `TEAMMATE_6C_TESTING.md`.
