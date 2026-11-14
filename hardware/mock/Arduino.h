// Minimal Arduino API mock so the sketch can be compiled and tested on a PC.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <string>
#include <vector>

#define F(x) x
#define INPUT 0
#define OUTPUT 1
#define HIGH 1
#define LOW 0

static uint8_t g_pins[20];
static uint8_t g_modes[20];

// Optional test hooks (used by harness_fsm.cpp; null for the LED harness).
// The write hook is called AFTER the pin value changes, with the old value.
// The read hook replaces digitalRead() for the pins it chooses to model.
static void (*g_write_hook)(uint8_t pin, uint8_t old_value, uint8_t new_value) = 0;
static int (*g_read_hook)(uint8_t pin) = 0;

// Ordered log of pin operations, only recorded when enabled.
static bool g_log_enabled = false;
static std::vector<std::string> g_events;
inline void g_log(const char *kind, uint8_t pin, int value) {
  if (g_log_enabled) g_events.push_back(std::string(kind) + std::to_string(pin) + "=" + std::to_string(value));
}

inline void pinMode(uint8_t pin, uint8_t mode) {
  g_modes[pin] = mode;
  g_log("M", pin, mode);
}
inline void digitalWrite(uint8_t pin, uint8_t value) {
  uint8_t old = g_pins[pin];
  g_pins[pin] = value;
  g_log("W", pin, value);
  if (g_write_hook) g_write_hook(pin, old, value);
}
inline int digitalRead(uint8_t pin) {
  int value = g_read_hook ? g_read_hook(pin) : g_pins[pin];
  g_log("R", pin, value);
  return value;
}
inline void delay(unsigned long) {}
inline void delayMicroseconds(unsigned int) {}

class String {
 public:
  std::string s;
  String() {}
  String(const char *c) : s(c) {}
  String(const std::string &x) : s(x) {}
  void reserve(unsigned) {}
  unsigned length() const { return s.size(); }
  String &operator+=(char c) { s += c; return *this; }
  String &operator=(const char *c) { s = c; return *this; }
  void trim() {
    while (!s.empty() && isspace((unsigned char)s.back())) s.pop_back();
    size_t i = 0;
    while (i < s.size() && isspace((unsigned char)s[i])) i++;
    s = s.substr(i);
  }
  bool startsWith(const char *p) const { return s.rfind(p, 0) == 0; }
  int indexOf(char c) const {
    size_t pos = s.find(c);
    return pos == std::string::npos ? -1 : (int)pos;
  }
  int indexOf(char c, unsigned int start) const {
    if (start >= s.size()) return -1;
    size_t pos = s.find(c, start);
    return pos == std::string::npos ? -1 : (int)pos;
  }
  String substring(unsigned int from) const {
    if (from >= s.size()) return String("");
    return String(s.substr(from));
  }
  String substring(unsigned int from, unsigned int to) const {
    if (from >= s.size() || to <= from) return String("");
    if (to > s.size()) to = (unsigned int)s.size();
    return String(s.substr(from, to - from));
  }
  long toInt() const { return atol(s.c_str()); }
  bool operator==(const char *c) const { return s == c; }
  bool operator!=(const char *c) const { return s != c; }
};

struct SerialMock {
  std::string in;
  size_t pos = 0;
  void begin(unsigned long) {}
  int available() { return (int)(in.size() - pos); }
  int read() { return in[pos++]; }
  void print(const char *v) { fputs(v, stdout); }
  void print(char v) { putchar(v); }
  void print(unsigned char v) { printf("%u", v); }
  void print(int v) { printf("%d", v); }
  void print(unsigned v) { printf("%u", v); }
  void print(long v) { printf("%ld", v); }
  void print(const String &v) { fputs(v.s.c_str(), stdout); }
  void println() { putchar('\n'); }
  template <class T> void println(T v) { print(v); putchar('\n'); }
};
extern SerialMock Serial;
