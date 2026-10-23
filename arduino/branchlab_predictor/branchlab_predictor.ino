#include <Arduino.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

const unsigned long BAUD_RATE = 9600;
const uint8_t HISTORY_LENGTH = 8;
const uint8_t WINDOW_SIZE = 16;
const uint8_t MINIMUM_SAMPLES = 8;

enum PredictorType {
  TWO_BIT,
  PERCEPTRON,
  ADAPTIVE,
  HYSTERESIS,
  META
};

PredictorType selectedPredictor = TWO_BIT;

uint8_t counterState;
int16_t perceptronWeights[HISTORY_LENGTH + 1];
int8_t history[HISTORY_LENGTH];

uint8_t primaryState;
int16_t alternativeWeights[HISTORY_LENGTH + 1];
int8_t alternativeHistory[HISTORY_LENGTH];

uint8_t primaryErrors[WINDOW_SIZE];
uint8_t alternativeErrors[WINDOW_SIZE];
uint8_t outcomeChanges[WINDOW_SIZE];
uint8_t disagreements[WINDOW_SIZE];

const uint8_t ADAPTIVE_WINDOW_SIZE = 8;
const uint8_t ADAPTIVE_ERROR_THRESHOLD = 4;

uint8_t adaptiveErrors[ADAPTIVE_WINDOW_SIZE];
uint8_t adaptiveErrorCount;
uint8_t adaptiveErrorPosition;

uint8_t windowCount;
uint8_t windowPosition;

uint8_t changeCount;
uint8_t disagreementCount;

int32_t metaWeights[6];

uint32_t totalPredictions;
uint32_t totalErrors;
uint32_t switchCount;
uint32_t lastSwitchPrediction;

uint8_t activePredictor;
uint8_t recoveryCount;

int8_t previousOutcome;
bool predictionPending;
uint8_t pendingPrediction;
uint8_t pendingActivePrediction;

String inputLine;

const char* predictorName(PredictorType type) {
  switch (type) {
    case TWO_BIT: return "Two-Bit Counter";
    case PERCEPTRON: return "Perceptron";
    case ADAPTIVE: return "Adaptive Predictor";
    case HYSTERESIS: return "Hysteresis Predictor";
    case META: return "Meta-Perceptron";
  }
  return "Unknown";
}

uint8_t clampCounter(int value) {
  if (value < 0) return 0;
  if (value > 3) return 3;
  return (uint8_t)value;
}

uint8_t predictCounter(uint8_t state) {
  return (state >> 1) & 1;
}

void updateCounter(uint8_t &state, uint8_t actual) {
  if (actual) {
    if (state < 3) state++;
  } else {
    if (state > 0) state--;
  }
}

void resetPerceptron(int16_t *weights, int8_t *branchHistory) {
  for (uint8_t i = 0; i <= HISTORY_LENGTH; i++) {
    weights[i] = 0;
  }

  for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
    branchHistory[i] = -1;
  }
}

int32_t perceptronScore(
  int16_t *weights,
  int8_t *branchHistory
) {
  int32_t score = weights[0];

  for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
    score += (int32_t)weights[i + 1] * branchHistory[i];
  }

  return score;
}

uint8_t predictPerceptron(
  int16_t *weights,
  int8_t *branchHistory
) {
  return perceptronScore(weights, branchHistory) >= 0 ? 1 : 0;
}

void updatePerceptron(
  int16_t *weights,
  int8_t *branchHistory,
  uint8_t actual
) {
  int8_t target = actual ? 1 : -1;
  int32_t score = perceptronScore(weights, branchHistory);
  const int16_t threshold = 29;

  if ((int32_t)target * score <= threshold) {
    weights[0] += target;

    for (uint8_t i = 0; i < HISTORY_LENGTH; i++) {
      weights[i + 1] += target * branchHistory[i];
    }
  }

  for (uint8_t i = 0; i < HISTORY_LENGTH - 1; i++) {
    branchHistory[i] = branchHistory[i + 1];
  }

  branchHistory[HISTORY_LENGTH - 1] = target;
}

void resetWindows() {
  memset(primaryErrors, 0, sizeof(primaryErrors));
  memset(alternativeErrors, 0, sizeof(alternativeErrors));
  memset(outcomeChanges, 0, sizeof(outcomeChanges));
  memset(disagreements, 0, sizeof(disagreements));
  memset(adaptiveErrors, 0, sizeof(adaptiveErrors));

  windowCount = 0;
  windowPosition = 0;
  changeCount = 0;
  disagreementCount = 0;
  adaptiveErrorCount = 0;
  adaptiveErrorPosition = 0;
}

bool updateAdaptiveErrorMonitor(uint8_t wasWrong) {
  adaptiveErrors[adaptiveErrorPosition] = wasWrong;

  adaptiveErrorPosition =
    (adaptiveErrorPosition + 1) % ADAPTIVE_WINDOW_SIZE;

  if (adaptiveErrorCount < ADAPTIVE_WINDOW_SIZE) {
    adaptiveErrorCount++;
  }

  if (adaptiveErrorCount < ADAPTIVE_WINDOW_SIZE) {
    return false;
  }

  uint8_t errors = 0;

  for (uint8_t i = 0; i < ADAPTIVE_WINDOW_SIZE; i++) {
    errors += adaptiveErrors[i];
  }

  return errors >= ADAPTIVE_ERROR_THRESHOLD;
}

void appendWindowValue(
  uint8_t *values,
  uint8_t value,
  uint8_t &count
) {
  if (count < WINDOW_SIZE) count++;
  values[windowPosition] = value;
}

uint16_t windowSum(const uint8_t *values, uint8_t count) {
  uint16_t sum = 0;

  for (uint8_t i = 0; i < count; i++) {
    sum += values[i];
  }

  return sum;
}

void resetPredictor(PredictorType type) {
  selectedPredictor = type;

  counterState = 0;
  primaryState = 0;

  resetPerceptron(perceptronWeights, history);
  resetPerceptron(alternativeWeights, alternativeHistory);
  resetWindows();

  for (uint8_t i = 0; i < 6; i++) {
    metaWeights[i] = 0;
  }

  totalPredictions = 0;
  totalErrors = 0;
  switchCount = 0;
  lastSwitchPrediction = 0;
  recoveryCount = 0;
  activePredictor = 0;
  previousOutcome = -1;

  predictionPending = false;
  pendingPrediction = 0;
}

void currentBasePredictions(
  uint8_t &primary,
  uint8_t &alternative
) {
  primary = predictCounter(primaryState);
  alternative = predictPerceptron(
    alternativeWeights,
    alternativeHistory
  );
}

void calculateMetaFeatures(
  uint8_t primary,
  uint8_t alternative,
  int16_t *features
) {
  uint16_t primarySum = windowSum(primaryErrors, windowCount);
  uint16_t alternativeSum = windowSum(
    alternativeErrors,
    windowCount
  );

  uint16_t changes = windowSum(outcomeChanges, changeCount);
  uint16_t disagreementsSum = windowSum(
    disagreements,
    disagreementCount
  );

  features[0] = 1;

  features[1] = windowCount
    ? (int16_t)(2 * primarySum / windowCount - 1)
    : -1;

  features[2] = windowCount
    ? (int16_t)(2 * alternativeSum / windowCount - 1)
    : -1;

  features[3] = windowCount
    ? (int16_t)(
        2 * ((int32_t)primarySum - alternativeSum)
        / windowCount
      )
    : 0;

  features[4] = changeCount
    ? (int16_t)(2 * changes / changeCount - 1)
    : -1;

  features[5] = disagreementCount
    ? (int16_t)(
        2 * disagreementsSum / disagreementCount - 1
      )
    : -1;
}

int32_t metaScore(const int16_t *features) {
  int32_t score = 0;

  for (uint8_t i = 0; i < 6; i++) {
    score += metaWeights[i] * features[i];
  }

  return score;
}

uint8_t choosePrediction() {
  uint8_t primary;
  uint8_t alternative;

  currentBasePredictions(primary, alternative);

  switch (selectedPredictor) {
    case TWO_BIT:
      return predictCounter(counterState);

    case PERCEPTRON:
      return predictPerceptron(perceptronWeights, history);

    case ADAPTIVE:
    case HYSTERESIS:
    case META:
      if (selectedPredictor == ADAPTIVE) {
        return activePredictor
          ? alternative
          : predictCounter(counterState);
      }

      if (selectedPredictor == HYSTERESIS) {
        return activePredictor
          ? alternative
          : predictCounter(counterState);
      }

      if (totalPredictions < MINIMUM_SAMPLES) {
        return predictCounter(counterState);
      }

      {
        int16_t features[6];
        calculateMetaFeatures(primary, alternative, features);
        int32_t score = metaScore(features);

        bool cooldownElapsed =
          totalPredictions - lastSwitchPrediction >= 8;

        if (cooldownElapsed) {
          if (!activePredictor && score > 0) {
            activePredictor = 1;
            switchCount++;
            lastSwitchPrediction = totalPredictions;
          } else if (activePredictor && score < 0) {
            activePredictor = 0;
            switchCount++;
            lastSwitchPrediction = totalPredictions;
          }
        }

        return activePredictor ? alternative : primary;
      }
  }

  return 0;
}

void updateWindows(
  uint8_t primaryWrong,
  uint8_t alternativeWrong,
  uint8_t actual,
  uint8_t primary,
  uint8_t alternative
) {
  primaryErrors[windowPosition] = primaryWrong;
  alternativeErrors[windowPosition] = alternativeWrong;

  if (previousOutcome >= 0) {
    outcomeChanges[windowPosition] =
      actual != (uint8_t)previousOutcome;
  } else {
    outcomeChanges[windowPosition] = 0;
  }

  disagreements[windowPosition] = primary != alternative;

  if (windowCount < WINDOW_SIZE) windowCount++;
  if (previousOutcome >= 0 && changeCount < WINDOW_SIZE) changeCount++;
  if (disagreementCount < WINDOW_SIZE) disagreementCount++;

  windowPosition = (windowPosition + 1) % WINDOW_SIZE;
}

void updatePredictor(uint8_t actual) {
  uint8_t primary;
  uint8_t alternative;

  currentBasePredictions(primary, alternative);

  uint8_t primaryWrong = primary != actual;
  uint8_t alternativeWrong = alternative != actual;

  if (selectedPredictor == TWO_BIT) {
    updateCounter(counterState, actual);
  } else if (selectedPredictor == PERCEPTRON) {
    updatePerceptron(perceptronWeights, history, actual);
  } else {
    updateWindows(
      primaryWrong,
      alternativeWrong,
      actual,
      primary,
      alternative
    );

    if (selectedPredictor == ADAPTIVE) {
      updateCounter(counterState, actual);
      updatePerceptron(
        alternativeWeights,
        alternativeHistory,
        actual
      );

      bool recoveryTriggered = updateAdaptiveErrorMonitor(
        pendingPrediction != actual
      );

      if (recoveryTriggered && activePredictor == 0) {
        activePredictor = 1;
        recoveryCount++;
      }
    } else if (selectedPredictor == HYSTERESIS) {
      updateCounter(counterState, actual);
      updatePerceptron(
        alternativeWeights,
        alternativeHistory,
        actual
      );

      if (windowCount >= MINIMUM_SAMPLES) {
        int16_t primaryRate = windowSum(
          primaryErrors, windowCount
        );
        int16_t alternativeRate = windowSum(
          alternativeErrors, windowCount
        );

        if (
          !activePredictor &&
          primaryRate - alternativeRate >= 3
        ) {
          activePredictor = 1;
          switchCount++;
        } else if (
          activePredictor &&
          alternativeRate - primaryRate >= 5
        ) {
          activePredictor = 0;
          switchCount++;
        }
      }
    } else {
      int16_t features[6];
      calculateMetaFeatures(primary, alternative, features);

      if (primaryWrong != alternativeWrong) {
        int8_t target = primaryWrong ? 1 : -1;
        int32_t score = metaScore(features);

        if ((int32_t)target * score <= 0) {
          for (uint8_t i = 0; i < 6; i++) {
            metaWeights[i] += target * features[i];
          }
        }
      }

      updateCounter(counterState, actual);
      updatePerceptron(
        alternativeWeights,
        alternativeHistory,
        actual
      );
    }

    previousOutcome = actual;
  }

  if (selectedPredictor != ADAPTIVE &&
      selectedPredictor != HYSTERESIS &&
      selectedPredictor != META) {
    previousOutcome = actual;
  }

  totalPredictions++;
}

bool parsePredictor(const String &name, PredictorType &type) {
  if (name == "TWO_BIT") type = TWO_BIT;
  else if (name == "PERCEPTRON") type = PERCEPTRON;
  else if (name == "ADAPTIVE") type = ADAPTIVE;
  else if (name == "HYSTERESIS") type = HYSTERESIS;
  else if (name == "META") type = META;
  else return false;

  return true;
}

void printStatus() {
  Serial.print(F("STATUS,"));
  Serial.print(predictorName(selectedPredictor));
  Serial.print(',');

  if (selectedPredictor == TWO_BIT) {
    Serial.print(counterState);
  } else {
    Serial.print(activePredictor);
  }

  Serial.print(',');
  Serial.print(totalPredictions);
  Serial.print(',');
  Serial.println(totalErrors);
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

    Serial.print(F("OK,RESET,"));
    Serial.println(command.substring(6));
    return;
  }

  if (command == "PREDICT") {
    if (predictionPending) {
      Serial.println(F("ERROR,UPDATE_REQUIRED"));
      return;
    }

    pendingPrediction = choosePrediction();
    pendingActivePrediction = activePredictor;
    predictionPending = true;

    Serial.print(F("PREDICTION,"));
    Serial.print(pendingPrediction);
    Serial.print(F(",STATE,"));

    if (selectedPredictor == TWO_BIT) {
      Serial.println(counterState);
    } else {
      Serial.println(activePredictor);
    }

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

    if (pendingPrediction != actual) totalErrors++;

    updatePredictor(actual);
    predictionPending = false;

    Serial.print(F("UPDATED,STATE,"));

    if (selectedPredictor == TWO_BIT) {
      Serial.print(counterState);
    } else {
      Serial.print(activePredictor);
    }

    Serial.print(F(",TOTAL,"));
    Serial.print(totalPredictions);
    Serial.print(F(",ERRORS,"));
    Serial.println(totalErrors);

    return;
  }

  if (command == "STATUS") {
    printStatus();
    return;
  }

  Serial.println(F("ERROR,UNKNOWN_COMMAND"));
}

void setup() {
  Serial.begin(BAUD_RATE);
  inputLine.reserve(48);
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