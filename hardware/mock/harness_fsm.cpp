// Test harness for the THREE_BIT_FSM firmware mode.
//
// IMPORTANT: this file contains a BEHAVIOURAL STAND-IN for the external ICs
// (the equations below). It exists only so the firmware's pin handling and
// serial protocol can be tested on a PC. It proves nothing about the real
// circuit, its wiring, or its electrical behaviour.
//
// stdin: one line per command. Lines starting with '@' configure the stand-in
// circuit and produce no output; all others go to the sketch.
//   @SET <t1><t2><t3>        force the true circuit state, e.g. @SET 010
//   @STUCK <t1|t2|t3> <0|1>  a state pin reads a constant level
//   @FLAKY                   state pins read inconsistently
//   @NOCLOCK                 circuit ignores clock edges
//   @NORESET                 circuit ignores RESET_N
//   @AFTERCLOCK flaky        after the next clock edge, state pins read flaky
//   @AFTERCLOCK 010          after the next clock edge, circuit is in 010
//   @CLEAR                   remove all faults (state unchanged)
//
// After each sketch command prints one line:
//   HW,clk=<rising edges>,edgeX=<X at each edge, e.g. 1>,rst=<RESET_N falls>,
//      X=<0/1>,CLK=<0/1>,RESET_N=<0/1>,leds=<D8..D12 as 5 digits>,
//      state=<true circuit state t1t2t3>,drv567=<writes to / OUTPUT mode on
//      D5..D7 during the command; must always be 0>
// Before the first command prints "SETUP,<pin modes D2..D7>,<ops>" so the
// start-up pin configuration order can be checked.
#include "Arduino.h"
#include <iostream>
#include <sstream>
#include <string>
SerialMock Serial;

static int t1 = 1, t2 = 0, t3 = 0;  // true circuit state
static bool f_noclock = false, f_noreset = false, f_flaky = false;
static int stuck[8];  // index 5..7: -1 = not stuck, else forced level
static int clk_edges = 0, rst_falls = 0;
static std::string edge_x;
static int flaky_toggle = 0;
static std::string after_clock;  // "", "flaky" or "010"

static void on_write(uint8_t pin, uint8_t old_value, uint8_t new_value) {
  if (pin == 4 && old_value == 1 && new_value == 0) {  // RESET_N falls
    rst_falls++;
    if (!f_noreset) { t1 = 1; t2 = 0; t3 = 0; }        // async reset to 100
  }
  if (pin == 3 && old_value == 0 && new_value == 1) {  // CLK rising edge
    clk_edges++;
    edge_x += std::to_string(g_pins[2]);
    if (!f_noclock && g_pins[4] == 1) {
      int x = g_pins[2];
      int n1 = x | t2;
      int n2 = (x & t1) | t3;
      int n3 = x & t2;
      t1 = n1; t2 = n2; t3 = n3;
    }
    if (after_clock == "flaky") { f_flaky = true; after_clock.clear(); }
    else if (after_clock == "010") { t1 = 0; t2 = 1; t3 = 0; after_clock.clear(); }
  }
}

static int on_read(uint8_t pin) {
  if (pin < 5 || pin > 7) return g_pins[pin];
  if (f_flaky) return (flaky_toggle++) & 1;
  if (stuck[pin] >= 0) return stuck[pin];
  return pin == 5 ? t1 : pin == 6 ? t2 : t3;
}

#include INO

static int driven_state_pins() {
  int n = 0;
  for (size_t i = 0; i < g_events.size(); i++) {
    const std::string &e = g_events[i];
    if (e.size() < 3) continue;
    bool state_pin = e[1] >= '5' && e[1] <= '7' && e[2] == '=';
    if (state_pin && e[0] == 'W') n++;
    if (state_pin && e[0] == 'M' && e.substr(3) == "1") n++;
  }
  return n;
}

static void print_hw() {
  int drv = driven_state_pins();
  printf("HW,clk=%d,edgeX=%s,rst=%d,X=%d,CLK=%d,RESET_N=%d,leds=%d%d%d%d%d,state=%d%d%d,drv567=%d\n",
         clk_edges, edge_x.c_str(), rst_falls, g_pins[2], g_pins[3], g_pins[4],
         g_pins[8], g_pins[9], g_pins[10], g_pins[11], g_pins[12], t1, t2, t3, drv);
  clk_edges = 0; rst_falls = 0; edge_x.clear();
  g_events.clear();
}

int main() {
  for (int i = 0; i < 8; i++) stuck[i] = -1;
  g_write_hook = on_write;
  g_read_hook = on_read;
  g_log_enabled = true;

  setup();

  // Pin configuration after setup(): modes of D2..D7 and the ordered op log.
  printf("SETUP,modes=");
  for (int p = 2; p <= 7; p++) printf("%d", g_modes[p]);
  printf(",ops=");
  for (size_t i = 0; i < g_events.size(); i++) {
    const std::string &e = g_events[i];
    // Only FSM pins D2..D7 matter here.
    if (e.size() >= 2 && e[1] >= '2' && e[1] <= '7' && (e.size() == 2 || e[2] == '=')) {
      printf("%s;", e.c_str());
    }
  }
  printf("\n");
  clk_edges = 0; rst_falls = 0; edge_x.clear(); g_events.clear();

  std::string line;
  while (std::getline(std::cin, line)) {
    if (!line.empty() && line[0] == '@') {
      std::istringstream in(line);
      std::string cmd, a, b;
      in >> cmd >> a >> b;
      if (cmd == "@SET" && a.size() == 3) { t1 = a[0]-'0'; t2 = a[1]-'0'; t3 = a[2]-'0'; }
      else if (cmd == "@STUCK") { int p = a == "t1" ? 5 : a == "t2" ? 6 : 7; stuck[p] = atoi(b.c_str()); }
      else if (cmd == "@FLAKY") f_flaky = true;
      else if (cmd == "@NOCLOCK") f_noclock = true;
      else if (cmd == "@NORESET") f_noreset = true;
      else if (cmd == "@AFTERCLOCK") after_clock = a;
      else if (cmd == "@CLEAR") { after_clock.clear(); f_flaky = f_noclock = f_noreset = false; for (int i = 0; i < 8; i++) stuck[i] = -1; }
      continue;
    }
    Serial.in = line + "\n";
    Serial.pos = 0;
    loop();
    print_hw();
  }
  return 0;
}
