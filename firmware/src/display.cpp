// ST7789V (TTH028BVS-01, 240 x 320 IPS) via LovyanGFX on SPI2, landscape 320 x 240, + LVGL 9 glue.
#define LGFX_USE_V1
#include <LovyanGFX.hpp>
#include <lvgl.h>

#include "hw.h"
#include "pins.h"

namespace {

class Panel : public lgfx::LGFX_Device {
  lgfx::Panel_ST7789 panel_;
  lgfx::Bus_SPI bus_;

 public:
  Panel() {
    auto b = bus_.config();
    b.spi_host = SPI2_HOST;
    b.spi_mode = 0;
    b.freq_write = 40000000;      // 40 MHz: margin for the FPC + ZIF; ST7789V is spec'd to 62.5 MHz
    b.freq_read = 16000000;
    b.pin_sclk = pins::TFT_SCK;
    b.pin_mosi = pins::TFT_MOSI;
    b.pin_miso = -1;
    b.pin_dc = pins::TFT_DC;
    b.dma_channel = SPI_DMA_CH_AUTO;
    bus_.config(b);
    panel_.setBus(&bus_);
    auto p = panel_.config();
    p.pin_cs = pins::TFT_CS;
    p.pin_rst = pins::TFT_RST;
    p.pin_busy = -1;
    p.panel_width = 240;
    p.panel_height = 320;
    p.offset_rotation = 0;
    p.readable = false;
    p.invert = true;              // IPS panels need colour inversion
    p.rgb_order = false;
    p.bus_shared = false;
    panel_.config(p);
    setPanel(&panel_);
  }
};

Panel tft;
constexpr int W = 320, H = 240, LINES = 20;
uint16_t buf1[W * LINES], buf2[W * LINES];
lv_display_t* disp = nullptr;
constexpr int BL_CH_FREQ = 20000;

void flush(lv_display_t* d, const lv_area_t* a, uint8_t* px) {
  const int w = a->x2 - a->x1 + 1, h = a->y2 - a->y1 + 1;
  tft.startWrite();
  tft.pushImageDMA(a->x1, a->y1, w, h, (lgfx::rgb565_t*)px);
  tft.waitDMA();
  tft.endWrite();
  lv_display_flush_ready(d);
}

}  // namespace

namespace display {

bool begin() {
  pinMode(pins::EN_3V3_SW_N, OUTPUT);
  digitalWrite(pins::EN_3V3_SW_N, LOW);     // display rail on
  delay(5);
  ledcAttach(pins::PWM_BL, BL_CH_FREQ, 10);
  ledcWrite(pins::PWM_BL, 0);
  if (!tft.init()) return false;
  tft.setRotation(1);                       // landscape; HS24CG003-ARX mounted with its FPC on the right
  tft.fillScreen(TFT_BLACK);

  lv_init();
  lv_tick_set_cb([]() -> uint32_t { return millis(); });
  disp = lv_display_create(W, H);
  lv_display_set_color_format(disp, LV_COLOR_FORMAT_RGB565_SWAPPED);
  lv_display_set_buffers(disp, buf1, buf2, sizeof(buf1), LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(disp, flush);
  return true;
}

// Backlight = 4 parallel white LEDs (Vf 3.2 V) fed from VIN_SYS (3.6-6.4 V) through R12 = 22 ohm.
// Peak current depends on the battery, so the PWM duty is scaled to keep the average at
// pct% of BL_FULL_MA (datasheet: 15-20 mA per LED). Call again when the battery voltage changes.
static uint8_t blPct = 0;
constexpr float BL_VF = 3.0f, BL_R = 44.0f, BL_FULL_MA = 70.0f;   // HS24CG003-ARX: 4 LEDs in parallel, Vf 3.0 V; R12 + R29 = 2 x 22 R

void setBacklight(uint8_t pct) {
  if (pct > 100) pct = 100;
  blPct = pct;
  float peak = (power::packVolts() - BL_VF) / BL_R * 1000.0f;   // mA when the FET is on
  float duty = peak > 1.0f ? (BL_FULL_MA * pct / 100.0f) / peak : 1.0f;
  if (duty > 1.0f) duty = 1.0f;                                  // weak cells: as bright as they allow
  ledcWrite(pins::PWM_BL, (uint32_t)(duty * 1023.0f));
}

void refreshBacklight() { setBacklight(blPct); }

void sleep() {
  setBacklight(0);
  tft.sleep();
  pinMode(pins::EN_3V3_SW_N, INPUT);        // gate pull-up turns the rail off
}

void tick() { lv_timer_handler(); }

}  // namespace display
