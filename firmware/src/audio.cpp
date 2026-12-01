// Speaker H-bridge (2 x AO3401A high side, 2 x AO3400A low side) on MCPWM with dead time.
// 3-level (class-BD) modulation at ~48 kHz: positive samples PWM half-bridge A while B sits on its
// low side, negative samples the reverse; silence = both low sides on (zero current, no pop).
// A gptimer ISR at the sample rate pops samples from a ring buffer; a decoder task fills it.
#include <LittleFS.h>
#include <codec2.h>
#include <driver/gptimer.h>
#include <driver/mcpwm_prelude.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

#include "hw.h"
#include "pins.h"

namespace {
constexpr uint32_t PWM_RES_HZ = 40000000;    // 40 MHz MCPWM timer
constexpr uint32_t PWM_PERIOD = 833;         // -> 48.0 kHz carrier, ~9.7-bit resolution
constexpr uint32_t DEAD_TICKS = 12;          // 300 ns dead time
constexpr uint8_t MAX_DUTY_PCT = 70;         // caps peak current (≈0.4 A into 8 Ω at 3.3 V)
constexpr size_t RING = 4096;

mcpwm_timer_handle_t pwmTimer;
mcpwm_oper_handle_t opA, opB;
mcpwm_cmpr_handle_t cmpA, cmpB;
mcpwm_gen_handle_t genAH, genAL, genBH, genBL;
gptimer_handle_t sampleTimer;

int16_t ring[RING];
volatile uint32_t head = 0, tail = 0;     // head: producer, tail: ISR consumer
volatile uint8_t volume = 70;
volatile uint8_t env = 0;
volatile bool stopFlag = false;
TaskHandle_t player = nullptr;
bool ready = false;

struct Job { char path[48]; bool voice; uint16_t beepHz; uint16_t beepMs; };
QueueHandle_t jobs;

bool IRAM_ATTR onSample(gptimer_handle_t, const gptimer_alarm_event_data_t*, void*) {
  int16_t s = 0;
  if (tail != head) { s = ring[tail & (RING - 1)]; tail = tail + 1; }
  int32_t d = pc::threeLevelDuty(s, PWM_PERIOD, volume, MAX_DUTY_PCT);
  mcpwm_comparator_set_compare_value(cmpA, d > 0 ? (uint32_t)d : 1);
  mcpwm_comparator_set_compare_value(cmpB, d < 0 ? (uint32_t)-d : 1);
  return false;
}

void setRate(uint32_t hz) {
  gptimer_alarm_config_t al = {};
  al.alarm_count = 1000000 / hz;
  al.reload_count = 0;
  al.flags.auto_reload_on_alarm = true;
  gptimer_set_alarm_action(sampleTimer, &al);
}

void push(const int16_t* s, size_t n) {
  for (size_t i = 0; i < n; ++i) {
    while (head - tail >= RING - 1) {
      if (stopFlag) return;
      vTaskDelay(1);
    }
    ring[head & (RING - 1)] = s[i];
    head = head + 1;
  }
}

void drain() {
  while (head != tail && !stopFlag) vTaskDelay(2);
}

void playC2(const char* path) {
  File f = LittleFS.open(path, "r");
  if (!f) return;
  uint8_t hdrb[pc::kC2HeaderBytes];
  pc::C2Header h;
  if (f.read(hdrb, sizeof(hdrb)) != sizeof(hdrb)) return;
  // parseC2Header also checks the length; give it the file size
  uint8_t probe[pc::kC2HeaderBytes];
  memcpy(probe, hdrb, sizeof(probe));
  h.mode = probe[4];
  h.frames = (uint16_t)(probe[6] | (probe[7] << 8));
  if (memcmp(probe, "C2V1", 4) != 0 || h.mode != 0) return;
  CODEC2* c2 = codec2_create(CODEC2_MODE_2400);
  if (!c2) return;
  setRate(8000);
  int16_t pcm[pc::kC2SamplesPerFrame];
  uint8_t bits[pc::kC2FrameBytes];
  for (uint16_t i = 0; i < h.frames && !stopFlag; ++i) {
    if (f.read(bits, sizeof(bits)) != sizeof(bits)) break;
    codec2_decode(c2, pcm, bits);
    env = pc::rmsLevel(pcm, pc::kC2SamplesPerFrame);
    push(pcm, pc::kC2SamplesPerFrame);
  }
  codec2_destroy(c2);
  drain();
}

void playAdp(const char* path) {
  File f = LittleFS.open(path, "r");
  if (!f) return;
  uint8_t hdr[pc::kAdpHeaderBytes];
  uint16_t rate;
  uint32_t samples;
  if (f.read(hdr, sizeof(hdr)) != sizeof(hdr) || !pc::parseAdpHeader(hdr, sizeof(hdr), &rate, &samples)) return;
  setRate(rate);
  pc::AdpcmState st;
  uint8_t in[64];
  int16_t pcm[128];
  uint32_t done = 0;
  while (done < samples && !stopFlag) {
    int n = f.read(in, sizeof(in));
    if (n <= 0) break;
    size_t k = 0;
    for (int i = 0; i < n && done < samples; ++i) {
      pcm[k++] = pc::adpcmDecodeNibble(st, in[i] & 15);
      if (++done < samples) { pcm[k++] = pc::adpcmDecodeNibble(st, in[i] >> 4); ++done; }
    }
    env = pc::rmsLevel(pcm, k);
    push(pcm, k);
  }
  drain();
}

void playBeep(uint16_t hz, uint16_t ms) {
  setRate(8000);
  int16_t pcm[80];
  uint32_t total = 8u * ms, phase = 0;
  for (uint32_t done = 0; done < total && !stopFlag; done += 80) {
    for (int i = 0; i < 80; ++i, ++phase) pcm[i] = ((phase * hz * 2 / 8000) & 1) ? 9000 : -9000;
    push(pcm, 80);
  }
  drain();
}

void playerTask(void*) {
  Job j;
  for (;;) {
    if (xQueueReceive(jobs, &j, portMAX_DELAY) != pdTRUE) continue;
    stopFlag = false;
    if (j.beepHz) playBeep(j.beepHz, j.beepMs);
    else if (j.voice) playC2(j.path);
    else playAdp(j.path);
    env = 0;
  }
}

void gen(mcpwm_oper_handle_t op, int gpio, bool invert, mcpwm_gen_handle_t* out) {
  mcpwm_generator_config_t g = {};
  g.gen_gpio_num = gpio;
  g.flags.invert_pwm = invert;
  ESP_ERROR_CHECK(mcpwm_new_generator(op, &g, out));
}

void halfBridge(mcpwm_oper_handle_t op, mcpwm_cmpr_handle_t cmp, mcpwm_gen_handle_t hi, mcpwm_gen_handle_t lo) {
  // base waveform on `hi`: HIGH from counter zero until compare -> high-side on-time
  mcpwm_generator_set_action_on_timer_event(
      hi, MCPWM_GEN_TIMER_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP, MCPWM_TIMER_EVENT_EMPTY, MCPWM_GEN_ACTION_HIGH));
  mcpwm_generator_set_action_on_compare_event(
      hi, MCPWM_GEN_COMPARE_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP, cmp, MCPWM_GEN_ACTION_LOW));
  mcpwm_dead_time_config_t dt = {};
  dt.posedge_delay_ticks = DEAD_TICKS;           // high side turns on late
  mcpwm_generator_set_dead_time(hi, hi, &dt);
  mcpwm_dead_time_config_t dl = {};
  dl.negedge_delay_ticks = DEAD_TICKS;           // low side = complement, turns on late
  dl.flags.invert_output = true;
  mcpwm_generator_set_dead_time(hi, lo, &dl);
}
}  // namespace

namespace audio {

void begin() {
  mcpwm_timer_config_t t = {};
  t.group_id = 0;
  t.clk_src = MCPWM_TIMER_CLK_SRC_DEFAULT;
  t.resolution_hz = PWM_RES_HZ;
  t.period_ticks = PWM_PERIOD;
  t.count_mode = MCPWM_TIMER_COUNT_MODE_UP;
  ESP_ERROR_CHECK(mcpwm_new_timer(&t, &pwmTimer));
  mcpwm_operator_config_t o = {};
  o.group_id = 0;
  ESP_ERROR_CHECK(mcpwm_new_operator(&o, &opA));
  ESP_ERROR_CHECK(mcpwm_new_operator(&o, &opB));
  mcpwm_operator_connect_timer(opA, pwmTimer);
  mcpwm_operator_connect_timer(opB, pwmTimer);
  mcpwm_comparator_config_t c = {};
  c.flags.update_cmp_on_tez = true;
  ESP_ERROR_CHECK(mcpwm_new_comparator(opA, &c, &cmpA));
  ESP_ERROR_CHECK(mcpwm_new_comparator(opB, &c, &cmpB));
  mcpwm_comparator_set_compare_value(cmpA, 1);
  mcpwm_comparator_set_compare_value(cmpB, 1);
  // P-FET gates are active LOW -> invert the high-side outputs in the GPIO matrix
  gen(opA, pins::AUD_AH, true, &genAH);
  gen(opA, pins::AUD_AL, false, &genAL);
  gen(opB, pins::AUD_BH, true, &genBH);
  gen(opB, pins::AUD_BL, false, &genBL);
  halfBridge(opA, cmpA, genAH, genAL);
  halfBridge(opB, cmpB, genBH, genBL);
  mcpwm_timer_enable(pwmTimer);
  mcpwm_timer_start_stop(pwmTimer, MCPWM_TIMER_START_NO_STOP);

  gptimer_config_t gt = {};
  gt.clk_src = GPTIMER_CLK_SRC_DEFAULT;
  gt.direction = GPTIMER_COUNT_UP;
  gt.resolution_hz = 1000000;
  ESP_ERROR_CHECK(gptimer_new_timer(&gt, &sampleTimer));
  gptimer_event_callbacks_t cb = {};
  cb.on_alarm = onSample;
  gptimer_register_event_callbacks(sampleTimer, &cb, nullptr);
  setRate(8000);
  gptimer_enable(sampleTimer);
  gptimer_start(sampleTimer);

  jobs = xQueueCreate(4, sizeof(Job));
  xTaskCreatePinnedToCore(playerTask, "audio", 24 * 1024, nullptr, 5, &player, 1);
  ready = true;
}

static bool enqueue(const char* path, bool voice, uint16_t hz = 0, uint16_t ms = 0) {
  if (!ready) return false;
  stop();
  Job j = {};
  if (path) strlcpy(j.path, path, sizeof(j.path));
  j.voice = voice;
  j.beepHz = hz;
  j.beepMs = ms;
  return xQueueSend(jobs, &j, 0) == pdTRUE;
}

bool playVoice(const char* path) { return LittleFS.exists(path) && enqueue(path, true); }
bool playCry(const char* path) { return LittleFS.exists(path) && enqueue(path, false); }
void beep(uint16_t hz, uint16_t ms) { enqueue(nullptr, false, hz, ms); }

void stop() {
  stopFlag = true;
  tail = head;          // drop queued samples -> bridge returns to both-low-sides-on
  xQueueReset(jobs);
}

bool busy() { return head != tail || env; }
uint8_t envelope() { return busy() ? env : 0; }
void setVolume(uint8_t pct) { volume = pct > 100 ? 100 : pct; }

void sleep() {
  if (!ready) return;
  stop();
  gptimer_stop(sampleTimer);
  mcpwm_timer_start_stop(pwmTimer, MCPWM_TIMER_STOP_EMPTY);
  // Release the pins: the gate resistors (P-gate pull-ups, N-gate pull-downs) hold all FETs off.
  for (int p : {pins::AUD_AH, pins::AUD_AL, pins::AUD_BH, pins::AUD_BL}) pinMode(p, INPUT);
}

}  // namespace audio
