// ESP32-S3-WROOM-1-N16 pin map — must match PROJECT_SPEC.md §3 and hardware/netlist/design.py
// (hardware/tools/netlist_check.py verifies the PCB netlist against the same table).
#pragma once
#include <stdint.h>

namespace pins {
// rev C.3 allocation (hardware/tools/pin_assign.py): each net leaves the module on the side facing it
constexpr int COLS[5] = {18, 3, 10, 17, 0};     // inputs, internal pull-ups, RTC capable (ext1 wake)
constexpr int ROWS[5] = {48, 47, 13, 12, 16};   // open-drain scan outputs, digital pad hold in sleep
constexpr int LID = 8;           // tactile switch to GND, 1 M pull-up; LOW = lid closed (RTC)
constexpr int VBAT_SENSE = 2;    // ADC1_CH1, 1 M / 470 k divider from VIN_SYS
// GPIO0 = COL4: strap pin with a 10 k pull-up; the BOOT switch (SW10) also pulls it low.
constexpr int TFT_SCK = 40;
constexpr int TFT_MOSI = 38;
constexpr int TFT_DC = 39;
constexpr int TFT_RST = 42;
constexpr int TFT_CS = 41;
constexpr int TFT_TE = 37;       // panel tearing-effect output
constexpr int PWM_BL = 36;       // AO3400A low side, backlight PWM
constexpr int EN_3V3_SW_N = 35;  // AO3401A load switch, LOW = display rail on
constexpr int PWM_DOME = 4;      // 2N7002, 2 white LEDs behind the blue dome
constexpr int AUD_AH = 11;       // P-FET gate (active LOW), 100 k pull-up
constexpr int AUD_AL = 9;        // N-FET gate (active HIGH), 100 k pull-down
constexpr int AUD_BH = 21;
constexpr int AUD_BL = 14;
constexpr int LED_R = 6;
constexpr int LED_Y = 7;
constexpr int LED_G = 1;
constexpr int LED_DOTS = 5;      // two red dots above the screen
constexpr int LED_WINDOW = 46;   // strap pin: LED + R to GND keeps it low at boot
constexpr int LED_COVER = 45;    // strap pin (VDD_SPI): cover LED + R to GND keeps it low at boot
constexpr int TP_IO15 = 15;      // spare, debug pad J5.6
}  // namespace pins
