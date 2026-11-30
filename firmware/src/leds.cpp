// Discrete LEDs on LEDC PWM. The dome and the R/Y/G lights follow the audio RMS envelope while
// a readout plays, so the lights "talk" like the anime Pokédex.
#include "hw.h"
#include "pins.h"

namespace {
constexpr uint32_t FREQ = 5000;
constexpr uint8_t RES = 10;
leds::Mode mode = leds::IDLE;
uint8_t scale = 60;           // global brightness %, lower = longer battery life
bool cover = false;
uint32_t modeStart = 0;

void out(int pin, uint32_t v1023) { ledcWrite(pin, v1023 * scale / 100); }
}  // namespace

namespace leds {

void begin() {
  for (int p : {pins::PWM_DOME, pins::LED_R, pins::LED_Y, pins::LED_G, pins::LED_DOTS, pins::LED_WINDOW,
                pins::LED_COVER})
    ledcAttach(p, FREQ, RES);
  setMode(SWEEP);
}

void setMode(Mode m) { mode = m; modeStart = millis(); }
void setBrightness(uint8_t pct) { scale = pct > 100 ? 100 : pct; }
void setCover(bool on) { cover = on; }

void update(uint32_t now, uint8_t envl) {
  uint32_t t = now - modeStart;
  uint32_t dome = 0, r = 0, y = 0, g = 0, dots = 0, win = 300, cov = cover ? 600 : 0;
  switch (mode) {
    case SWEEP: {   // boot: light sweep across dome -> R -> Y -> G -> dots
      int step = (t / 120) % 6;
      dome = step == 0 ? 1023 : 200;
      r = step == 1 ? 1023 : 0;
      y = step == 2 ? 1023 : 0;
      g = step == 3 ? 1023 : 0;
      dots = step >= 4 ? 1023 : 0;
      if (t > 1500) setMode(IDLE);
      break;
    }
    case IDLE: {    // slow breathing dome, dots dim
      uint32_t ph = (t / 8) % 512;
      dome = 120 + (ph < 256 ? ph : 511 - ph) * 2;
      dots = 150;
      break;
    }
    case SPEAKING: {
      uint32_t e = (uint32_t)envl * 4;   // 0..1020
      dome = 250 + e * 3 / 4;
      r = envl > 40 ? e : 0;
      y = envl > 90 ? e : 0;
      g = envl > 140 ? e : 0;
      dots = 300 + e / 2;
      break;
    }
    case LOWBATT:
      r = ((t / 500) & 1) ? 1023 : 0;
      dome = 60;
      break;
    case OFF:
      win = 0;
      cov = 0;
      break;
  }
  out(pins::PWM_DOME, dome > 1023 ? 1023 : dome);
  out(pins::LED_R, r > 1023 ? 1023 : r);
  out(pins::LED_Y, y > 1023 ? 1023 : y);
  out(pins::LED_G, g > 1023 ? 1023 : g);
  out(pins::LED_DOTS, dots > 1023 ? 1023 : dots);
  out(pins::LED_WINDOW, win);
  out(pins::LED_COVER, cov);
}

}  // namespace leds
