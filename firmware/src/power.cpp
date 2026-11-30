// Battery monitor (VIN_SYS through 1 M / 470 k on GPIO1) and deep sleep (lid switch driven).
#include <esp_sleep.h>

#include "hw.h"
#include "pins.h"

namespace {
float filtered = 0;
uint32_t lastSample = 0;
const char* reason = "power-on";
}  // namespace

namespace power {

void begin() {
  analogReadResolution(12);
  analogSetPinAttenuation(pins::VBAT_SENSE, ADC_11db);
  filtered = pc::packVoltsFromAdcMv(analogReadMilliVolts(pins::VBAT_SENSE));
  switch (esp_sleep_get_wakeup_cause()) {
    case ESP_SLEEP_WAKEUP_EXT1: {
      uint64_t m = esp_sleep_get_ext1_wakeup_status();
      reason = (m & (1ULL << pins::LID)) ? "lid opened" : "key";
      break;
    }
    case ESP_SLEEP_WAKEUP_UNDEFINED: reason = "power-on"; break;
    default: reason = "other"; break;
  }
}

float packVolts() {
  uint32_t now = millis();
  if (now - lastSample >= 200) {
    lastSample = now;
    float v = pc::packVoltsFromAdcMv(analogReadMilliVolts(pins::VBAT_SENSE));
    filtered += (v - filtered) * 0.1f;   // ~2 s time constant: ignores audio sag
  }
  return filtered;
}

int percent() { return pc::batteryPercent(packVolts()); }
pc::BattState state() { return pc::batteryState(packVolts()); }
const char* wakeReason() { return reason; }

void deepSleep(bool lidIsClosed) {
  audio::sleep();
  leds::setMode(leds::OFF);
  leds::update(millis(), 0);
  for (int p : {pins::PWM_DOME, pins::LED_R, pins::LED_Y, pins::LED_G, pins::LED_DOTS, pins::LED_WINDOW,
                pins::LED_COVER}) {
    ledcDetach(p);
    pinMode(p, INPUT);   // LED + resistor to GND: no current from a floating pin
  }
  display::sleep();
  keys::prepareSleep(lidIsClosed);
  Serial.flush();
  esp_deep_sleep_start();
  for (;;) {}
}

}  // namespace power
