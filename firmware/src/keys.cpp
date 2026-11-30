// 5 x 5 key matrix, 1 kHz scan from an esp_timer callback, debounce + ghost masking in pokecore.
#include <driver/gpio.h>
#include <driver/rtc_io.h>
#include <esp_sleep.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

#include "hw.h"
#include "pins.h"

namespace {
pc::MatrixDecoder decoder(20);   // 20 ms debounce at 1 kHz
QueueHandle_t q;
esp_timer_handle_t timer;
volatile uint32_t lastActivity = 0;
volatile bool lid = false;
uint8_t lidCount = 0;

void scanOnce(void*) {
  uint8_t raw[pc::kRows];
  for (int r = 0; r < pc::kRows; ++r) {
    gpio_set_level((gpio_num_t)pins::ROWS[r], 0);   // drive this row low (open drain)
    esp_rom_delay_us(8);                               // settle: 45 k pull-up x ~50 pF FFC
    uint8_t bits = 0;
    for (int c = 0; c < pc::kCols; ++c)
      if (!gpio_get_level((gpio_num_t)pins::COLS[c])) bits |= 1 << c;
    gpio_set_level((gpio_num_t)pins::ROWS[r], 1);   // release
    raw[r] = bits;
  }
  pc::KeyEvent ev[8];
  int n = decoder.scan(raw, ev, 8);
  for (int i = 0; i < n; ++i) xQueueSend(q, &ev[i], 0);
  if (n) lastActivity = (uint32_t)(esp_timer_get_time() / 1000);
  // lid switch: LOW = closed; 20 ms debounce
  bool closed = !gpio_get_level((gpio_num_t)pins::LID);
  if (closed != lid) {
    if (++lidCount >= 20) { lid = closed; lidCount = 0; }
  } else {
    lidCount = 0;
  }
}
}  // namespace

namespace keys {

void begin() {
  q = xQueueCreate(32, sizeof(pc::KeyEvent));
  for (int r : pins::ROWS) {
    gpio_hold_dis((gpio_num_t)r);
    gpio_set_direction((gpio_num_t)r, GPIO_MODE_OUTPUT_OD);
    gpio_set_level((gpio_num_t)r, 1);
  }
  for (int c : pins::COLS) {
    rtc_gpio_deinit((gpio_num_t)c);
    gpio_set_direction((gpio_num_t)c, GPIO_MODE_INPUT);
    gpio_set_pull_mode((gpio_num_t)c, GPIO_PULLUP_ONLY);
  }
  rtc_gpio_deinit((gpio_num_t)pins::LID);
  gpio_set_direction((gpio_num_t)pins::LID, GPIO_MODE_INPUT);   // external 1 M pull-up
  lid = !gpio_get_level((gpio_num_t)pins::LID);
  lastActivity = millis();
  esp_timer_create_args_t a = {};
  a.callback = scanOnce;
  a.name = "keys";
  esp_timer_create(&a, &timer);
  esp_timer_start_periodic(timer, 1000);   // 1 kHz
}

bool next(pc::KeyEvent* ev) { return xQueueReceive(q, ev, 0) == pdTRUE; }
bool lidClosed() { return lid; }
uint32_t lastActivityMs() { return lastActivity; }

void prepareSleep(bool lidIsClosed) {
  esp_timer_stop(timer);
  // Rows held low so any key pulls its column low; columns keep RTC pull-ups in sleep.
  for (int r : pins::ROWS) {
    gpio_set_direction((gpio_num_t)r, GPIO_MODE_OUTPUT);
    gpio_set_level((gpio_num_t)r, 0);
    gpio_hold_en((gpio_num_t)r);
  }
  gpio_deep_sleep_hold_en();
  uint64_t mask = 0;
  if (lidIsClosed) {
    // Lid closed: only opening the lid wakes us (LID goes HIGH through its 1 M pull-up).
    rtc_gpio_init((gpio_num_t)pins::LID);
    rtc_gpio_set_direction((gpio_num_t)pins::LID, RTC_GPIO_MODE_INPUT_ONLY);
    mask = 1ULL << pins::LID;
    esp_sleep_enable_ext1_wakeup(mask, ESP_EXT1_WAKEUP_ANY_HIGH);
  } else {
    // Lid open (idle timeout): any key wakes us.
    for (int c : pins::COLS) {
      rtc_gpio_init((gpio_num_t)c);
      rtc_gpio_set_direction((gpio_num_t)c, RTC_GPIO_MODE_INPUT_ONLY);
      rtc_gpio_pullup_en((gpio_num_t)c);
      rtc_gpio_pulldown_dis((gpio_num_t)c);
      mask |= 1ULL << c;
    }
    esp_sleep_enable_ext1_wakeup(mask, ESP_EXT1_WAKEUP_ANY_LOW);
  }
}

}  // namespace keys
