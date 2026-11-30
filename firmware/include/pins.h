// ESP32-S3-WROOM-1-N16 pin map — must match PROJECT_SPEC.md §3 and hardware/netlist/design.py
// (hardware/tools/netlist_check.py verifies the PCB netlist against the same table).
#pragma once
#include <stdint.h>

namespace pins {
constexpr int TFT_CS = 0;        // strap pin: 10 k pull-up, BOOT button to GND
constexpr int VBAT_SENSE = 1;    // ADC1_CH0, 1 M / 470 k divider from VIN_SYS
constexpr int LID = 3;           // tactile switch to GND, 1 M pull-up; LOW = lid closed
constexpr int COLS[5] = {2, 4, 5, 6, 7};      // inputs, internal pull-ups, RTC capable
constexpr int ROWS[5] = {8, 9, 10, 11, 12};   // open-drain scan outputs
constexpr int TFT_SCK = 13;
constexpr int TFT_MOSI = 14;
constexpr int TFT_DC = 15;
constexpr int TFT_RST = 16;
constexpr int PWM_BL = 17;       // AO3400A low side, backlight PWM
constexpr int EN_3V3_SW_N = 18;  // AO3401A load switch, LOW = display rail on
constexpr int PWM_DOME = 21;     // 2N7002, 2 white LEDs behind the blue dome
constexpr int AUD_AH = 35;       // P-FET gate (active LOW), 100 k pull-up
constexpr int AUD_AL = 36;       // N-FET gate (active HIGH), 100 k pull-down
constexpr int AUD_BH = 37;
constexpr int AUD_BL = 38;
constexpr int LED_R = 39;
constexpr int LED_Y = 40;
constexpr int LED_G = 41;
constexpr int LED_DOTS = 42;     // two red dots above the screen
constexpr int LED_WINDOW = 45;   // strap pin (VDD_SPI): LED + R to GND keeps it low at boot
constexpr int LED_COVER = 47;    // yellow light on the cover board, through the hinge FFC
constexpr int TFT_TE = 48;       // panel tearing-effect output
constexpr int TP_IO46 = 46;      // spare test pad (strap: leave floating)
}  // namespace pins
