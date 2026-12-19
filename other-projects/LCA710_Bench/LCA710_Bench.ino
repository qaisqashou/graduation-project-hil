// Standalone Mega 2560 test. Disconnect the Aurelia from both LCA710 outputs.
// D5 -> 240 ohms -> pin 1, Mega GND -> pin 2. Use a separate 5 V pull-up
// through 10 kOhm to pin 6 and its return on pin 4. Leave pins 3 and 5 open.
// Restore hil_firmware before reconnecting the machine or dashboard.

constexpr int FLOW_PIN = 5;
constexpr unsigned long HALF_PERIOD_US = 27000UL;  // Matches hil_firmware/FlowPulse.h
constexpr unsigned int CYCLES = 100;
constexpr unsigned long BURST_US = 2UL * CYCLES * HALF_PERIOD_US;

bool running = false;
bool highLevel = false;
unsigned long startedAt = 0;

void finishBurst() {
  digitalWrite(FLOW_PIN, LOW);
  running = false;
  highLevel = false;
}

void setup() {
  digitalWrite(FLOW_PIN, LOW);
  pinMode(FLOW_PIN, OUTPUT);
  Serial.begin(115200);
  Serial.println(F("LCA710 bench ready. D5 LOW. Send START or STOP with newline."));
}

void readCommand() {
  static char line[6];
  static byte length = 0;
  if (!Serial.available()) return;
  const char c = Serial.read();
  if (c == '\r') return;
  if (c != '\n') {
    // Saturate the length on overflow so a longer line cannot trigger START.
    if (length < sizeof(line)) line[length++] = c;
    return;
  }
  if (length == 4 && memcmp(line, "STOP", 4) == 0) {
    finishBurst();
    Serial.println(F("Stopped. D5 LOW."));
  } else if (!running && length == 5 && memcmp(line, "START", 5) == 0) {
    Serial.println(F("D5 running 100 cycles at 18.52 Hz."));
    startedAt = micros();
    running = true;
    highLevel = true;
    digitalWrite(FLOW_PIN, HIGH);
  }
  length = 0;
}

void loop() {
  readCommand();
  if (!running) return;

  // Derive each edge from the same start time to avoid accumulating drift.
  const unsigned long elapsed = micros() - startedAt;
  if (elapsed >= BURST_US) {
    finishBurst();
    Serial.println(F("Done. D5 LOW. Send START to repeat."));
    return;
  }
  const bool nextHigh = ((elapsed / HALF_PERIOD_US) % 2) == 0;
  if (nextHigh != highLevel) {
    highLevel = nextHigh;
    digitalWrite(FLOW_PIN, highLevel ? HIGH : LOW);
  }
}
