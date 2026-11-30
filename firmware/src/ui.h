#pragma once
#include <Arduino.h>

#include "pokecore.h"

namespace ui {
struct Settings {
  uint8_t volume = 70, backlight = 60, ledBrightness = 60;
  uint16_t sleepSec = 90;
  bool registeredOnly = false, sortByName = false;
};
Settings& settings();
void begin();                         // build screens (call after display::begin)
void onKey(pc::Key k);                // debounced key press
void tick(uint32_t nowMs);            // keypad timeout, waveform, battery icon
bool speaking();
void showLowBattery(float volts);
}
