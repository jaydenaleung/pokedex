// Hardware drivers: display, keys, audio, LEDs, power. Implemented in the matching .cpp files.
#pragma once
#include <Arduino.h>

#include "pokecore.h"

namespace display {
bool begin();                       // power the rail, init panel + LVGL
void setBacklight(uint8_t pct);     // 0..100 (PWM on the low-side FET, battery-compensated)
void refreshBacklight();            // re-apply after the battery voltage changed
void sleep();                       // panel off, rail off
void tick();                        // lv_timer_handler()
}

namespace keys {
void begin();                       // 1 kHz scan timer + event queue
bool next(pc::KeyEvent* ev);        // pop one debounced event (non-blocking)
bool lidClosed();
uint32_t lastActivityMs();
void prepareSleep(bool lidIsClosed);   // rows low + ext1 wake config
}

namespace audio {
void begin();
bool playVoice(const char* path);   // Codec2 2400 file (C2V1)
bool playCry(const char* path);     // IMA-ADPCM file (ADP1)
void beep(uint16_t hz, uint16_t ms);
void stop();
bool busy();
uint8_t envelope();                 // 0..255 RMS of what is playing now (for LEDs / waveform)
void setVolume(uint8_t pct);
void sleep();                       // bridge off (all four FETs off)
}

namespace leds {
enum Mode : uint8_t { IDLE, SPEAKING, SWEEP, LOWBATT, OFF };
void begin();
void setMode(Mode m);
void setBrightness(uint8_t pct);    // global LED scale (battery life)
void update(uint32_t nowMs, uint8_t audioEnvelope);
void setCover(bool on);
}

namespace power {
void begin();
float packVolts();                  // filtered VIN_SYS
int percent();
pc::BattState state();
[[noreturn]] void deepSleep(bool lidIsClosed);
const char* wakeReason();
}
