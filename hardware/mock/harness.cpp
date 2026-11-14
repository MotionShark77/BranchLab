// Feeds commands (one per stdin line) to the sketch and, after each command,
// prints the LED pin states as "PINS,<FSM D12><Meta D11><Hysteresis D10>
// <Adaptive D9><Perceptron D8>" (Phase 6A Option A: the five prediction LEDs).
// PREDICT and UPDATE no longer drive LEDs; only the LEDS command does.
#include "Arduino.h"
#include <iostream>
#include <string>
SerialMock Serial;
#include INO

int main() {
  setup();
  std::string line;
  while (std::getline(std::cin, line)) {
    Serial.in = line + "\n";
    Serial.pos = 0;
    loop();
    printf("PINS,%d%d%d%d%d\n", g_pins[12], g_pins[11], g_pins[10], g_pins[9], g_pins[8]);
  }
  return 0;
}
