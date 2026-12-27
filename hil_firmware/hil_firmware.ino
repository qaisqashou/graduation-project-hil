#include <ArduinoJson.h>
#include "FlowPulse.h"

#if ARDUINOJSON_VERSION_MAJOR >= 7
using HilJsonDocument = JsonDocument;
#else
using HilJsonDocument = StaticJsonDocument<512>;
#endif

// ==============================================================================
// ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards
// Arduino Mega HIL firmware for the G1_BREW_001 test
// Canonical connections: docs/aurelia-hil/20_current_wiring_map.md
// PC817 CH1 OUT/G -> board P26/P25; CH2 OUT/G -> P23/P22.
// Output topology/jumpers and pulse acceptance still require bench verification.
// ==============================================================================

// --- Output Pins (Arduino generating inputs for the Control Board) ---
// Relays (Active LOW for most 5V relay modules)
const int PIN_RELAY_TEMP_COLD = 2; // IN2 / Relay 2: Cold NTC resistor (150 kOhm)
const int PIN_RELAY_TEMP_HOT  = 3; // IN1 / Relay 1: Hot NTC resistor (5 kOhm)
const int PIN_RELAY_LP_FULL   = 4; // IN3 / Relay 3: LP Water Level Contact

const bool RELAY_ON = LOW;
const bool RELAY_OFF = HIGH;

// Optocouplers for Flowmeters (Active HIGH pushes the LED on PC817)
const int PIN_OPTO_FLOW_G1    = 5; // PC817 Channel 1
const int PIN_OPTO_FLOW_G2    = 6; // PC817 Channel 2

const bool OPTO_OFF = LOW;

// --- Button Relay Pins ---
// true = accept only Group 1 button 1 (g1, btn_index 0) for a single-relay bench test.
// Must be false for normal use: true also drops buttons 2-5 of both groups and the hot-water key.
const bool G1_BUTTON1_ONLY = false;
const int PIN_BTN_G1_1 = 30; // IN4
const int PIN_BTN_G1_2 = 31; // IN5
const int PIN_BTN_G1_3 = 32; // IN6
const int PIN_BTN_G1_4 = 33; // IN7
const int PIN_BTN_G1_5 = 34; // IN8
const int PIN_BTN_G2_1 = 35; // IN9
const int PIN_BTN_G2_2 = 36; // IN10
const int PIN_BTN_G2_3 = 37; // IN11
const int PIN_BTN_G2_4 = 38; // IN12
const int PIN_BTN_G2_5 = 39; // IN13
const int PIN_BTN_HW   = 40; // IN14

// --- Input Pins (Arduino reading outputs from the Control Board) ---
// 220 VAC detector module, as built: board pin 7/6/5/10/1 -> L1/L2/L3/L4/L5,
// N1-N5 -> main Neutral. SO outputs are active LOW (LOW = 230 V present).
const int PIN_SENSE_EV1    = 22; // SO5 <- L5 <- board pin 1 (Group 1 Valve)
const int PIN_SENSE_EV2    = 23; // not connected since channel 4 moved to the heater; reads 0 (Group 2 Valve)
const int PIN_SENSE_EVL    = 24; // SO2 <- L2 <- board pin 6 (Fill Valve)
const int PIN_SENSE_EVHW   = 25; // SO1 <- L1 <- board pin 7 (Hot Water Valve)
const int PIN_SENSE_PM     = 26; // SO3 <- L3 <- board pin 5 (Pump Motor)
const int PIN_SENSE_HEATER = 27; // SO4 <- L4 <- board pin 10 (Heater Enable ON/OFF)

// --- Internal State ---
int pm = 0, ev1 = 0, ev2 = 0, evl = 0, evhw = 0, heater = 0;
String current_temp_state = "cold";
String current_lp_state = "low";
FlowPulse flow1(PIN_OPTO_FLOW_G1);
FlowPulse flow2(PIN_OPTO_FLOW_G2);

// Default physics assumptions for unmonitored sensors
String pressure_switch = "unknown";
float pressure_bar = 0.0;
float temp_c = 20.0;

// --- Button Press Timers (Non-blocking, one per relay) ---
// This 250 ms timer only releases the button contact; it does not end water flow.
// Brew durations are controlled by the dashboard (brewControl.js), not this timer.
// Each relay is timed on its own so presses on different buttons can overlap
// (e.g. an automatic G1 Stop while a G2 button is being pressed).
const int BTN_PINS[] = {
  PIN_BTN_G1_1, PIN_BTN_G1_2, PIN_BTN_G1_3, PIN_BTN_G1_4, PIN_BTN_G1_5,
  PIN_BTN_G2_1, PIN_BTN_G2_2, PIN_BTN_G2_3, PIN_BTN_G2_4, PIN_BTN_G2_5,
  PIN_BTN_HW
};
const int BTN_COUNT = sizeof(BTN_PINS) / sizeof(BTN_PINS[0]);
bool btnPressed[BTN_COUNT] = {false};
unsigned long btnPressStarted[BTN_COUNT] = {0};
const unsigned long BUTTON_PRESS_MS = 250;

int buttonSlot(int pin) {
  for (int i = 0; i < BTN_COUNT; i++) {
    if (BTN_PINS[i] == pin) return i;
  }
  return -1;
}

// Collect complete JSON lines without blocking button release or flow pulses.
char commandBuffer[512];
size_t commandLength = 0;
bool discardCommand = false;

bool readCommandLine() {
  // Bound work per loop even if commands arrive continuously.
  for (int bytesRead = 0; bytesRead < 64 && Serial.available(); bytesRead++) {
    char ch = Serial.read();
    if (ch == '\n') {
      bool ready = !discardCommand && commandLength > 0;
      commandBuffer[commandLength] = '\0';
      commandLength = 0;
      discardCommand = false;
      if (ready) return true;
    } else if (!discardCommand) {
      if (commandLength < sizeof(commandBuffer) - 1) {
        commandBuffer[commandLength++] = ch;
      } else {
        // Ignore an oversized line completely, then recover at its newline.
        discardCommand = true;
      }
    }
  }
  return false;
}

// --- Telemetry Timer ---
unsigned long lastTelemetryTime = 0;
const unsigned long TELEMETRY_INTERVAL = 500; 

void setup() {
  Serial.begin(115200);
  while (!Serial) { ; }

  // 1. Initialize Board Input Emulators (Outputs)
  // Preload inactive levels before enabling outputs on active-LOW relays.
  digitalWrite(PIN_RELAY_TEMP_COLD, RELAY_OFF);
  digitalWrite(PIN_RELAY_TEMP_HOT, RELAY_OFF);
  digitalWrite(PIN_RELAY_LP_FULL, RELAY_OFF);
  digitalWrite(PIN_OPTO_FLOW_G1, OPTO_OFF);
  digitalWrite(PIN_OPTO_FLOW_G2, OPTO_OFF);
  pinMode(PIN_RELAY_TEMP_COLD, OUTPUT);
  pinMode(PIN_RELAY_TEMP_HOT, OUTPUT);
  pinMode(PIN_RELAY_LP_FULL, OUTPUT);
  pinMode(PIN_OPTO_FLOW_G1, OUTPUT);
  pinMode(PIN_OPTO_FLOW_G2, OUTPUT);

  // Set safe startup defaults: Cold, Low Level, No Flow
  digitalWrite(PIN_RELAY_TEMP_COLD, RELAY_ON);
  digitalWrite(PIN_RELAY_TEMP_HOT, RELAY_OFF);
  digitalWrite(PIN_RELAY_LP_FULL, RELAY_OFF);
  digitalWrite(PIN_OPTO_FLOW_G1, OPTO_OFF);
  digitalWrite(PIN_OPTO_FLOW_G2, OPTO_OFF);

  // Initialize Button Relays
  for (int i = 0; i < BTN_COUNT; i++) {
    digitalWrite(BTN_PINS[i], RELAY_OFF);
    pinMode(BTN_PINS[i], OUTPUT);
  }

  // 2. Initialize Board Output Sensors (Inputs)
  pinMode(PIN_SENSE_PM, INPUT_PULLUP);
  pinMode(PIN_SENSE_EV1, INPUT_PULLUP);
  pinMode(PIN_SENSE_EV2, INPUT_PULLUP);
  pinMode(PIN_SENSE_EVL, INPUT_PULLUP);
  pinMode(PIN_SENSE_EVHW, INPUT_PULLUP);
  pinMode(PIN_SENSE_HEATER, INPUT_PULLUP);
}

void loop() {
  unsigned long currentMillis = millis();

  // =========================================================
  // 1. Process Commands from Dashboard
  // =========================================================
  if (readCommandLine()) {
    HilJsonDocument doc;
    if (!deserializeJson(doc, commandBuffer)) {
      String cmd = doc["cmd"].as<String>();
      String value = doc["value"].as<String>();

      // Temperature Control (Relays 1 & 2)
      if (cmd == "set_temp") {
        current_temp_state = value;
        if (value == "cold") {
          digitalWrite(PIN_RELAY_TEMP_HOT, RELAY_OFF);
          digitalWrite(PIN_RELAY_TEMP_COLD, RELAY_ON);
        } else if (value == "hot") {
          digitalWrite(PIN_RELAY_TEMP_COLD, RELAY_OFF);
          digitalWrite(PIN_RELAY_TEMP_HOT, RELAY_ON);
        } else { // missing
          digitalWrite(PIN_RELAY_TEMP_COLD, RELAY_OFF);
          digitalWrite(PIN_RELAY_TEMP_HOT, RELAY_OFF);
        }
      }
      // Level Control (Relay 3)
      else if (cmd == "set_lp") {
        current_lp_state = value;
        if (value == "full") {
          digitalWrite(PIN_RELAY_LP_FULL, RELAY_ON);
        } else {
          digitalWrite(PIN_RELAY_LP_FULL, RELAY_OFF);
        }
      }
      else if (cmd == "set_flow1" || cmd == "set_flow2") {
        FlowPulse& flow = cmd == "set_flow1" ? flow1 : flow2;
        FlowPulse::Mode mode = FlowPulse::Off;
        if (value == "good") mode = FlowPulse::Brew;
        else if (value == "meter_test") mode = FlowPulse::Meter;
        flow.select(mode, currentMillis);
      }
      else if (cmd == "flow_keepalive") {
        flow1.keepAlive(currentMillis);
        flow2.keepAlive(currentMillis);
      }
      // Button Press Control (Non-Blocking)
      else if (cmd == "btn_press") {
        String group = doc["group"].as<String>();
        // Missing/non-integer indexes must never default to button 1.
        int btn_index = doc["btn_index"].is<int>() ? doc["btn_index"].as<int>() : -1;
        int targetPin = -1;

        if (group == "g1") {
          if (btn_index == 0) targetPin = PIN_BTN_G1_1;
          else if (btn_index == 1) targetPin = PIN_BTN_G1_2;
          else if (btn_index == 2) targetPin = PIN_BTN_G1_3;
          else if (btn_index == 3) targetPin = PIN_BTN_G1_4;
          else if (btn_index == 4) targetPin = PIN_BTN_G1_5;
        }
        else if (group == "g2") {
          if (btn_index == 0) targetPin = PIN_BTN_G2_1;
          else if (btn_index == 1) targetPin = PIN_BTN_G2_2;
          else if (btn_index == 2) targetPin = PIN_BTN_G2_3;
          else if (btn_index == 3) targetPin = PIN_BTN_G2_4;
          else if (btn_index == 4) targetPin = PIN_BTN_G2_5;
        }
        else if (group == "hw") {
          targetPin = PIN_BTN_HW;
        }

        if (G1_BUTTON1_ONLY && targetPin != PIN_BTN_G1_1) {
          targetPin = -1;
        }

        // A repeat of the same button during its 250ms press is ignored;
        // other buttons are pressed independently.
        int slot = buttonSlot(targetPin);
        if (slot != -1 && !btnPressed[slot]) {
          digitalWrite(targetPin, RELAY_ON);
          btnPressed[slot] = true;
          btnPressStarted[slot] = millis();
        }
      }
    }
  }

  // =========================================================
  // 1b. Auto-Release Buttons
  // =========================================================
  currentMillis = millis();
  for (int i = 0; i < BTN_COUNT; i++) {
    if (btnPressed[i] && currentMillis - btnPressStarted[i] >= BUTTON_PRESS_MS) {
      digitalWrite(BTN_PINS[i], RELAY_OFF);
      btnPressed[i] = false;
    }
  }

  // =========================================================
  // 2. Read real board outputs before updating either flow channel.
  // =========================================================
  pm     = (digitalRead(PIN_SENSE_PM) == LOW) ? 1 : 0;
  ev1    = (digitalRead(PIN_SENSE_EV1) == LOW) ? 1 : 0;
  ev2    = (digitalRead(PIN_SENSE_EV2) == LOW) ? 1 : 0;
  evl    = (digitalRead(PIN_SENSE_EVL) == LOW) ? 1 : 0;
  evhw   = (digitalRead(PIN_SENSE_EVHW) == LOW) ? 1 : 0;
  heater = (digitalRead(PIN_SENSE_HEATER) == LOW) ? 1 : 0;

  flow1.update(currentMillis, pm && ev1);
  flow2.update(currentMillis, pm && ev2);

  // =========================================================
  // 4. Send Telemetry
  // =========================================================
  if (currentMillis - lastTelemetryTime >= TELEMETRY_INTERVAL) {
    lastTelemetryTime = currentMillis;

    HilJsonDocument txDoc;
    txDoc["t_ms"] = currentMillis;
    txDoc["pm"] = pm;
    txDoc["ev1"] = ev1;
    txDoc["ev2"] = ev2;
    txDoc["evl"] = evl;
    txDoc["evhw"] = evhw;
    txDoc["heater"] = heater;
    txDoc["lp"] = current_lp_state; 
    txDoc["flow1_hz"] = flow1.frequency();
    txDoc["flow2_hz"] = flow2.frequency();
    txDoc["flow1_mode"] = flow1.modeName();
    txDoc["flow2_mode"] = flow2.modeName();
    txDoc["temp_c"] = current_temp_state == "hot" ? 92.0 : 20.0;
    txDoc["pressure_switch"] = pressure_switch;
    txDoc["pressure_bar"] = pressure_bar;
    txDoc["fault"] = "unknown"; // No alarm input is wired from the Aurelia.
    
    serializeJson(txDoc, Serial);
    Serial.println();
  }
}
