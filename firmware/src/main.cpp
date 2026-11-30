// Handheld Kanto-style Pokédex — ESP32-S3-WROOM-1-N16 firmware entry point.
// Radio: never initialised (no Wi-Fi/BLE code is linked). Console: USB-CDC.
// Power: the lid switch is the power switch — lid closed -> deep sleep (~50 µA), lid open -> wake.
#include <Arduino.h>

#include "dexdb.h"
#include "hw.h"
#include "ui.h"

static uint32_t lowSince = 0;

void setup() {
  Serial.begin(115200);
  // Wi-Fi/BT: never initialised. No radio library is linked (platformio.ini lib_ignore), so the RF
  // block stays powered down and its RAM is never claimed.
  power::begin();
  keys::begin();
  // Lid closed at power-on/wake (e.g. batteries inserted with the lid shut): go straight back to sleep.
  delay(30);
  if (keys::lidClosed()) power::deepSleep(true);
  leds::begin();
  display::begin();
  audio::begin();
  dex::begin();
  ui::begin();
  display::setBacklight(ui::settings().backlight);
  Serial.printf("Pokedex up: wake=%s  battery=%.2f V (%d%%)  entries=%d\n", power::wakeReason(), power::packVolts(),
                power::percent(), dex::count());
}

void loop() {
  uint32_t now = millis();
  pc::KeyEvent ev;
  while (keys::next(&ev))
    if (ev.pressed) ui::onKey(ev.key);

  ui::tick(now);
  leds::update(now, audio::envelope());
  display::tick();

  // Lid closed -> sleep immediately (wake on lid open).
  if (keys::lidClosed()) power::deepSleep(true);
  // Idle timeout (lid open, nothing playing) -> sleep, wake on any key.
  if (!ui::speaking() && now - keys::lastActivityMs() > ui::settings().sleepSec * 1000UL) power::deepSleep(false);
  // Battery cut-off at 3.6 V (sustained 5 s, so audio peaks don't trip it).
  if (power::state() == pc::BattState::CUTOFF) {
    if (!lowSince) { lowSince = now; ui::showLowBattery(power::packVolts()); }
    if (now - lowSince > 5000) power::deepSleep(keys::lidClosed());
  } else {
    lowSince = 0;
  }
  delay(5);
}
