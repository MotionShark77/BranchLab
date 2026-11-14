// BranchLab: hardware branch predictor with an LED display (Arduino Uno).
//
// Predictors mirror the Python backend exactly:
//   TWO_BIT       -> backend/predictors.py  TwoBitPredictor
//   PERCEPTRON    -> backend/perceptron.py  PerceptronPredictor
//                    (history 8, threshold 10, learning rate 1)
//   THREE_BIT_FSM -> PHYSICAL circuit (74HC74 x2, 74HC08, 74HC04). The
//                    Arduino only drives X/CLK/RESET_N and READS t1..t3 from
//                    the ICs. It does NOT compute the next state itself.
//
// Phase 6A Option A — five prediction LEDs (physical wiring UNCONFIRMED):
//   D8  Perceptron        prediction (1 = TAKEN, 0 = NOT TAKEN)
//   D9  Adaptive          prediction
//   D10 Hysteresis        prediction
//   D11 Meta-Perceptron   prediction
//   D12 Three-bit FSM     prediction (read from t2 on the external ICs)
//
// LEDs are driven ONLY by the LEDS command. PREDICT and UPDATE do not
// change LED state. Python computes software predictions and sends them.
//
// Physical FSM pins (fixed by the circuit design):
//   D2 = X (output)   D3 = CLK (output, rising edge)   D4 = RESET_N (output,
//   active low)   D5 = t1, D6 = t2, D7 = t3 (inputs; never driven).
//   prediction = t2. Reset state = 100.
//
// Sequence per branch: LEDS,p,a,h,m -> Arduino reads t2, drives all five
// LEDs, replies LEDS_OK. Then UPDATE,x -> Arduino clocks FSM, replies UPDATED.

#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

const unsigned long BAUD_RATE = 9600;

// Phase 6A Option A: one LED per predictor (physical wiring UNCONFIRMED).
const uint8_t PIN_LED_PERCEPTRON = 8;   // D8
const uint8_t PIN_LED_ADAPTIVE   = 9;   // D9
const uint8_t PIN_LED_HYSTERESIS = 10;  // D10
const uint8_t PIN_LED_META       = 11;  // D11
const uint8_t PIN_LED_FSM        = 12;  // D12  (physical t2 reading)

const uint8_t LED_PINS[] = {8, 9, 10, 11, 12};
const uint8_t LED_COUNT = 5;

// External three-bit FSM circuit (pin map fixed by the hardware design).
const uint8_t PIN_FSM_X = 2;
const uint8_t PIN_FSM_CLK = 3;
const uint8_t PIN_FSM_RESET_N = 4;
const uint8_t PIN_FSM_T1 = 5;
const uint8_t PIN_FSM_T2 = 6;
const uint8_t PIN_FSM_T3 = 7;

// Timing is far longer than 74HC-series needs at 5 V (tens of ns); confirm
// against the datasheet when the circuit exists.
const unsigned int FSM_SETTLE_US = 10;
const unsigned int FSM_CLOCK_HIGH_US = 10;
const unsigned int FSM_RESET_HOLD_US = 100;
const unsigned int FSM_SAMPLE_GAP_US = 5;
const uint8_t FSM_READ_ATTEMPTS = 3;

// State byte = (t1 << 2) | (t2 << 1) | t3. Valid: 000, 100, 110, 111.
const uint8_t FSM_STATE_RESET = 4;  // 100

const uint8_t HISTORY_LENGTH = 8;
const int32_t PERCEPTRON_THRESHOLD = 10;
const int8_t PERCEPTRON_LEARNING_RATE = 1;

enum PredictorType {
  TWO_BIT,
  PERCEPTRON,
  THREE_BIT_FSM
};

enum FsmReadStatus {
  FSM_READ_OK,
  FSM_READ_UNSTABLE,
  FSM_READ_INVALID
};

PredictorType selectedPredictor = TWO_BIT;

uint8_t counterState;
int16_t perceptronWeights[HISTORY_LENGTH + 1];
int8_t perceptronHistory[HISTORY_LENGTH];

uint32_t totalPredictions;
uint32_t totalErrors;

bool predictionPending;
uint8_t pendingPrediction;

// Physical FSM bookkeeping. Values come from digitalRead() of t1..t3 only.
uint8_t fsmLastState;    // last state successfully read from the circuit
uint8_t fsmStateBefore;  // state read at PREDICT (before clocking)
bool hwFault;            // latched until RESET,THREE_BIT_FSM succeeds

String inputLine;

const char* predictorName(PredictorType type) {
  switch (type) {
    case TWO_BIT: return "Two-Bit Counter";
    case PERCEPTRON: return "Perceptron";
    case THREE_BIT_FSM: return "Three-Bit FSM (hardware)";
  }
  return "Unknown";
}

// ------------------------------------------------------------------ LEDs --

void setLed(uint8_t pin, bool on) {
  digitalWrite(pin, on ? HIGH : LOW);
}

void clearLeds() {
  for (uint8_t i = 0; i < LED_COUNT; i++) {
    digitalWrite(LED_PINS[i], LOW);
  }
}

// Wiring check at power-up: every LED lights once, in order.
void ledSelfTest() {
  for (uint8_t i = 0; i < LED_COUNT; i++) {
    digitalWrite(LED_PINS[i], HIGH);
    delay(120);
    digitalWrite(LED_PINS[i], LOW);
  }
}

void showCounterState() {
  // Phase 6A: state LEDs are not used; this stub is kept for reference only.
  // LEDs are exclusively controlled by the LEDS command (Option A).
}

// ------------------------------------------------------------ Two-bit ------

uint8_t predictCounter() {
  return (counterState >> 1) & 1;
}

void updateCounter(uint8_t actual) {
  if (actual) {
    if (counterState < 3) counterState++;
  } else {
    if (counterState > 0) counterState--;
  }
}

// --------------------------------------------------------- Perceptron ------

void resetPerceptron() {
  for (uint8_t i = 0; i <= HISTORY_LENGTH; i++) {
    perceptronWeights[i] = 0;
  }

  for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
    perceptronHistory[i] = -1;
  }
}

int32_t perceptronScore() {
  int32_t score = perceptronWeights[0];

  for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
    score += (int32_t)perceptronWeights[i + 1] * perceptronHistory[i];
  }

  return score;
}

uint8_t predictPerceptron() {
  return perceptronScore() >= 0 ? 1 : 0;
}

void updatePerceptron(uint8_t actual) {
  int8_t actualSign = actual ? 1 : -1;
  int32_t score = perceptronScore();
  int8_t predictedSign = score >= 0 ? 1 : -1;
  int32_t magnitude = score < 0 ? -score : score;

  if (predictedSign != actualSign || magnitude <= PERCEPTRON_THRESHOLD) {
    perceptronWeights[0] += PERCEPTRON_LEARNING_RATE * actualSign;

    for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
      perceptronWeights[i + 1] +=
        PERCEPTRON_LEARNING_RATE * actualSign * perceptronHistory[i];
    }
  }

  for (uint8_t i = 0; i < HISTORY_LENGTH - 1; i++) {
    perceptronHistory[i] = perceptronHistory[i + 1];
  }

  perceptronHistory[HISTORY_LENGTH - 1] = actualSign;
}

// ------------------------------------------------- Physical three-bit FSM --

// Idle levels are written BEFORE the pins become outputs so RESET_N never
// glitches low and CLK never glitches high at start-up. t1..t3 are plain
// inputs (no pull-up): the Arduino must never drive the IC outputs.
void initFsmPins() {
  digitalWrite(PIN_FSM_RESET_N, HIGH);
  digitalWrite(PIN_FSM_CLK, LOW);
  digitalWrite(PIN_FSM_X, LOW);

  pinMode(PIN_FSM_RESET_N, OUTPUT);
  pinMode(PIN_FSM_CLK, OUTPUT);
  pinMode(PIN_FSM_X, OUTPUT);

  pinMode(PIN_FSM_T1, INPUT);
  pinMode(PIN_FSM_T2, INPUT);
  pinMode(PIN_FSM_T3, INPUT);
}

uint8_t sampleFsmPins() {
  return (digitalRead(PIN_FSM_T1) ? 4 : 0)
       | (digitalRead(PIN_FSM_T2) ? 2 : 0)
       | (digitalRead(PIN_FSM_T3) ? 1 : 0);
}

bool isValidFsmState(uint8_t state) {
  return state == 0 || state == 4 || state == 6 || state == 7;
}

// Two consecutive samples must agree (up to FSM_READ_ATTEMPTS tries), and the
// result must be one of the four valid states. Otherwise nothing is reported.
// A rejected reading is still copied to `state` so the caller can print it.
FsmReadStatus readFsmState(uint8_t &state) {
  for (uint8_t attempt = 0; attempt < FSM_READ_ATTEMPTS; attempt++) {
    uint8_t first = sampleFsmPins();
    delayMicroseconds(FSM_SAMPLE_GAP_US);
    uint8_t second = sampleFsmPins();

    if (first == second) {
      state = first;
      return isValidFsmState(first) ? FSM_READ_OK : FSM_READ_INVALID;
    }
  }

  return FSM_READ_UNSTABLE;
}

// Exactly one rising edge on CLK.
void pulseFsmClock() {
  digitalWrite(PIN_FSM_CLK, HIGH);
  delayMicroseconds(FSM_CLOCK_HIGH_US);
  digitalWrite(PIN_FSM_CLK, LOW);
}

// Active-low reset pulse with CLK low and X low, so it cannot produce a clock
// edge. Returns the state read back afterwards (expected 100).
FsmReadStatus resetFsmHardware(uint8_t &state) {
  digitalWrite(PIN_FSM_CLK, LOW);
  digitalWrite(PIN_FSM_X, LOW);
  delayMicroseconds(FSM_SETTLE_US);

  digitalWrite(PIN_FSM_RESET_N, LOW);
  delayMicroseconds(FSM_RESET_HOLD_US);
  digitalWrite(PIN_FSM_RESET_N, HIGH);
  delayMicroseconds(FSM_SETTLE_US);

  return readFsmState(state);
}

void printFsmBits(uint8_t state) {
  Serial.print((char)('0' + ((state >> 2) & 1)));
  Serial.print((char)('0' + ((state >> 1) & 1)));
  Serial.print((char)('0' + (state & 1)));
}

void printFsmReadError(FsmReadStatus status, uint8_t state) {
  if (status == FSM_READ_UNSTABLE) {
    Serial.println(F("ERROR,HW_READ_UNSTABLE"));
  } else {
    Serial.print(F("ERROR,HW_STATE_INVALID,"));
    printFsmBits(state);
    Serial.println();
  }
}

void failHardware() {
  hwFault = true;
  predictionPending = false;
}

// Read state before PREDICT. Latches a fault if it cannot be trusted.
bool readFsmForPredict() {
  uint8_t state = 0;
  FsmReadStatus status = readFsmState(state);

  if (status != FSM_READ_OK) {
    failHardware();
    printFsmReadError(status, state);
    return false;
  }

  fsmLastState = state;
  fsmStateBefore = state;
  return true;
}

// One branch update on the real circuit: re-check the state, drive X, pulse
// CLK once, read the new state. The next state is whatever the ICs produce.
// On failure prints the error, latches the fault and returns false.
bool stepFsmHardware(uint8_t actual) {
  uint8_t state = 0;
  FsmReadStatus status = readFsmState(state);

  if (status != FSM_READ_OK) {
    failHardware();
    printFsmReadError(status, state);
    return false;
  }

  if (state != fsmStateBefore) {
    failHardware();
    Serial.println(F("ERROR,HW_STATE_CHANGED"));
    return false;
  }

  digitalWrite(PIN_FSM_X, actual ? HIGH : LOW);
  delayMicroseconds(FSM_SETTLE_US);
  pulseFsmClock();
  delayMicroseconds(FSM_SETTLE_US);

  status = readFsmState(state);

  if (status != FSM_READ_OK) {
    failHardware();
    printFsmReadError(status, state);
    return false;
  }

  fsmLastState = state;
  return true;
}

// ------------------------------------------------------ Predictor control --

void resetPredictor(PredictorType type) {
  selectedPredictor = type;

  counterState = 0;
  resetPerceptron();

  totalPredictions = 0;
  totalErrors = 0;
  predictionPending = false;
  pendingPrediction = 0;

  fsmLastState = 0;
  fsmStateBefore = 0;
  hwFault = false;

  clearLeds();
  // (Option A) LEDs are cleared on reset; individual LED roles are set by the LEDS command.
}

uint8_t choosePrediction() {
  if (selectedPredictor == TWO_BIT) return predictCounter();
  return predictPerceptron();
}

void updatePredictor(uint8_t actual) {
  if (selectedPredictor == TWO_BIT) {
    updateCounter(actual);
  } else if (selectedPredictor == PERCEPTRON) {
    updatePerceptron(actual);
  }
  // THREE_BIT_FSM: the state change already happened in the external ICs.

  totalPredictions++;
}

// STATE reported over serial: counter value (0-3), perceptron score, or the
// FSM bits t1 t2 t3 read from the circuit as a number (100=4 110=6 111=7 000=0).
int32_t reportedState() {
  if (selectedPredictor == TWO_BIT) return counterState;
  if (selectedPredictor == THREE_BIT_FSM) return fsmLastState;
  return perceptronScore();
}

// -------------------------------------------------------- Serial protocol --

bool parsePredictor(const String &name, PredictorType &type) {
  if (name == "TWO_BIT") type = TWO_BIT;
  else if (name == "PERCEPTRON") type = PERCEPTRON;
  else if (name == "THREE_BIT_FSM") type = THREE_BIT_FSM;
  else return false;

  return true;
}

void handleCommand(String command) {
  command.trim();

  if (command == "PING") {
    Serial.println(F("PONG,BranchLab,1"));
    return;
  }

  if (command.startsWith("RESET,")) {
    PredictorType type;

    if (!parsePredictor(command.substring(6), type)) {
      Serial.println(F("ERROR,UNKNOWN_PREDICTOR"));
      return;
    }

    resetPredictor(type);

    if (type == THREE_BIT_FSM) {
      uint8_t state = 0;
      FsmReadStatus status = resetFsmHardware(state);

      if (status != FSM_READ_OK) {
        hwFault = true;
        printFsmReadError(status, state);
        return;
      }

      if (state != FSM_STATE_RESET) {
        hwFault = true;
        Serial.print(F("ERROR,RESET_FAILED,"));
        printFsmBits(state);
        Serial.println();
        return;
      }

      fsmLastState = state;
    }

    Serial.print(F("OK,RESET,"));
    Serial.println(command.substring(6));
    return;
  }

  if (command == "PREDICT") {
    if (predictionPending) {
      Serial.println(F("ERROR,UPDATE_REQUIRED"));
      return;
    }

    if (selectedPredictor == THREE_BIT_FSM) {
      if (hwFault) {
        Serial.println(F("ERROR,HW_FAULT"));
        return;
      }

      if (!readFsmForPredict()) return;

      pendingPrediction = (fsmStateBefore >> 1) & 1;  // prediction = t2
    } else {
      pendingPrediction = choosePrediction();
    }

    predictionPending = true;

    // Phase 6A: LEDs are driven only by the LEDS command, not by PREDICT.

    Serial.print(F("PREDICTION,"));
    Serial.print(pendingPrediction);
    Serial.print(F(",STATE,"));
    Serial.println(reportedState());
    return;
  }

  if (command.startsWith("UPDATE,")) {
    if (!predictionPending) {
      Serial.println(F("ERROR,PREDICTION_REQUIRED"));
      return;
    }

    String value = command.substring(7);

    if (value != "0" && value != "1") {
      Serial.println(F("ERROR,INVALID_OUTCOME"));
      return;
    }

    uint8_t actual = value.toInt();

    if (selectedPredictor == THREE_BIT_FSM && !stepFsmHardware(actual)) {
      return;  // error already printed, fault latched, no counters changed
    }

    bool miss = pendingPrediction != actual;

    if (miss) totalErrors++;

    updatePredictor(actual);
    predictionPending = false;

    // Phase 6A: LEDs are driven only by the LEDS command, not by UPDATE.

    Serial.print(F("UPDATED,STATE,"));
    Serial.print(reportedState());
    Serial.print(F(",TOTAL,"));
    Serial.print(totalPredictions);
    Serial.print(F(",ERRORS,"));
    Serial.print(totalErrors);

    if (selectedPredictor == THREE_BIT_FSM) {
      // Extra fields (physical FSM only): actual outcome and the state read
      // from the circuit before the clock pulse.
      Serial.print(F(",ACTUAL,"));
      Serial.print(actual);
      Serial.print(F(",BEFORE,"));
      Serial.print(fsmStateBefore);
    }

    Serial.println();
    return;
  }

  if (command == "STATUS") {
    if (selectedPredictor == THREE_BIT_FSM) {
      if (hwFault) {
        Serial.println(F("ERROR,HW_FAULT"));
        return;
      }

      uint8_t live = 0;
      FsmReadStatus status = readFsmState(live);

      if (status != FSM_READ_OK) {
        printFsmReadError(status, live);
        return;
      }

      fsmLastState = live;
    }

    Serial.print(F("STATUS,"));
    Serial.print(predictorName(selectedPredictor));
    Serial.print(',');
    Serial.print(reportedState());
    Serial.print(',');
    Serial.print(totalPredictions);
    Serial.print(',');
    Serial.println(totalErrors);
    return;
  }

  if (command.startsWith("LEDS")) {
    if (!command.startsWith("LEDS,")) {
      Serial.println(F("ERROR,INVALID_LED_VALUES"));
      return;
    }

    // Format: LEDS,<perceptron>,<adaptive>,<hysteresis>,<meta>
    // Each value must be 0 or 1.  Arduino reads the physical FSM t2 for the
    // fifth prediction and drives all five LEDs (Option A: D8-D12).
    // This command sets the prediction handshake so UPDATE can follow.

    String rest = command.substring(5);
    int i1 = rest.indexOf(',');
    int i2 = i1 >= 0 ? rest.indexOf(',', i1 + 1) : -1;
    int i3 = i2 >= 0 ? rest.indexOf(',', i2 + 1) : -1;

    if (i1 < 0 || i2 < 0 || i3 < 0) {
      Serial.println(F("ERROR,INVALID_LED_VALUES"));
      return;
    }

    String sp = rest.substring(0, i1);
    String sa = rest.substring(i1 + 1, i2);
    String sh = rest.substring(i2 + 1, i3);
    String sm = rest.substring(i3 + 1);

    if ((sp != "0" && sp != "1") ||
        (sa != "0" && sa != "1") ||
        (sh != "0" && sh != "1") ||
        (sm != "0" && sm != "1")) {
      Serial.println(F("ERROR,INVALID_LED_VALUES"));
      return;
    }

    if (predictionPending) {
      Serial.println(F("ERROR,UPDATE_REQUIRED"));
      return;
    }

    if (hwFault) {
      Serial.println(F("ERROR,HW_FAULT"));
      return;
    }

    uint8_t state = 0;
    FsmReadStatus status = readFsmState(state);

    if (status != FSM_READ_OK) {
      failHardware();
      printFsmReadError(status, state);
      return;
    }

    fsmLastState   = state;
    fsmStateBefore = state;

    uint8_t fsmPred   = (state >> 1) & 1;  // prediction = t2
    pendingPrediction = fsmPred;
    predictionPending = true;

    setLed(PIN_LED_PERCEPTRON, sp.toInt());
    setLed(PIN_LED_ADAPTIVE,   sa.toInt());
    setLed(PIN_LED_HYSTERESIS, sh.toInt());
    setLed(PIN_LED_META,       sm.toInt());
    setLed(PIN_LED_FSM,        fsmPred);

    Serial.print(F("LEDS_OK,FSM_PRED,"));
    Serial.print(fsmPred);
    Serial.print(F(",FSM_STATE,"));
    Serial.println(state);
    return;
  }

  Serial.println(F("ERROR,UNKNOWN_COMMAND"));
}

void setup() {
  initFsmPins();  // first: put RESET_N/CLK/X in a defined idle state

  Serial.begin(BAUD_RATE);
  inputLine.reserve(48);

  for (uint8_t i = 0; i < LED_COUNT; i++) {
    pinMode(LED_PINS[i], OUTPUT);
  }

  ledSelfTest();
  resetPredictor(TWO_BIT);

  Serial.println(F("READY,BranchLab,1"));
}

void loop() {
  while (Serial.available() > 0) {
    char incoming = Serial.read();

    if (incoming == '\n') {
      handleCommand(inputLine);
      inputLine = "";
    } else if (incoming != '\r') {
      if (inputLine.length() < 48) {
        inputLine += incoming;
      } else {
        inputLine = "";
        Serial.println(F("ERROR,COMMAND_TOO_LONG"));
      }
    }
  }
}
