// Host-side unit tests for lib/pokecore (matrix decoder, battery curve, Codec2 framing,
// IMA-ADPCM, keypad entry, T9). Runs under PlatformIO `pio test -e native` (Unity) or
// standalone: `python tools/host_test.py` (builds with zig c++, no PlatformIO needed).
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "pokecore.h"

#ifdef UNITY_INCLUDE_CONFIG_H
#include <unity.h>
#define CHECK(c) TEST_ASSERT_TRUE(c)
#else
static int g_fail = 0, g_pass = 0;
#define CHECK(c)                                                         \
  do {                                                                   \
    if (c) ++g_pass;                                                     \
    else { ++g_fail; printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } \
  } while (0)
#endif

using namespace pc;

static int feed(MatrixDecoder& d, const uint8_t raw[kRows], int ticks, KeyEvent* ev, int max) {
  int n = 0;
  for (int t = 0; t < ticks; ++t) n += d.scan(raw, ev + n, max - n);
  return n;
}

void test_keymap() {
  CHECK(keyAt(0, 0) == K_1);
  CHECK(keyAt(1, 4) == K_0);
  CHECK(keyAt(2, 3) == K_SEARCH);
  CHECK(keyAt(3, 2) == K_LEFT);
  CHECK(keyAt(4, 3) == K_MENU);
  CHECK(keyAt(4, 4) == K_NONE);
  CHECK(keyDigit(K_0) == 0 && keyDigit(K_7) == 7 && keyDigit(K_OK) == -1);
}

void test_debounce() {
  MatrixDecoder d(20);
  KeyEvent ev[8];
  uint8_t raw[kRows] = {0};
  raw[3] = 1 << 1;   // DOWN
  CHECK(feed(d, raw, 19, ev, 8) == 0);   // not yet stable
  CHECK(feed(d, raw, 1, ev, 8) == 1 && ev[0].key == K_DOWN && ev[0].pressed);
  // 5 ms bounce back to open must not release
  uint8_t open[kRows] = {0};
  CHECK(feed(d, open, 5, ev, 8) == 0);
  CHECK(feed(d, raw, 30, ev, 8) == 0 && d.isDown(K_DOWN));
  CHECK(feed(d, open, 20, ev, 8) == 1 && ev[0].key == K_DOWN && !ev[0].pressed);
}

void test_ghost() {
  uint8_t raw[kRows] = {0};
  raw[0] = 0b00011;   // 1 + 2
  raw[1] = 0b00001;   // 6  -> rectangle corners (0,0),(0,1),(1,0): phantom 7
  CHECK(hasGhostPattern(raw));
  uint8_t ok[kRows] = {0};
  ok[0] = 0b00001;
  ok[1] = 0b00001;    // two keys in one column only: no ghost
  CHECK(!hasGhostPattern(ok));
  MatrixDecoder d(1);
  KeyEvent ev[16];
  uint8_t one[kRows] = {0};
  one[0] = 0b00001;
  d.scan(one, ev, 16);   // '1' down
  // now phantom-producing pattern including the ghost (1,1)=7: no new presses accepted
  uint8_t four[kRows] = {0};
  four[0] = 0b00011;
  four[1] = 0b00011;
  CHECK(d.scan(four, ev, 16) == 0);
  CHECK(d.isDown(K_1) && !d.isDown(K_7));
}

void test_battery() {
  CHECK(batteryPercent(6.4f) == 100);
  CHECK(batteryPercent(3.6f) == 0);
  CHECK(batteryPercent(4.88f) == 50);   // 1.22 V / cell
  int last = 101;
  for (float v = 6.4f; v >= 3.5f; v -= 0.05f) {   // monotonic non-increasing
    int p = batteryPercent(v);
    CHECK(p <= last);
    last = p;
  }
  CHECK(fabsf(packVoltsFromAdcMv(1000.0f) - 3.1277f) < 0.001f);
  CHECK(batteryState(5.0f) == BattState::OK);
  CHECK(batteryState(4.2f) == BattState::WARN);
  CHECK(batteryState(3.5f) == BattState::CUTOFF);
}

void test_codec2_framing() {
  uint8_t buf[kC2HeaderBytes + 3 * kC2FrameBytes] = {'C', '2', 'V', '1', 0, 0, 3, 0};
  C2Header h;
  CHECK(parseC2Header(buf, sizeof(buf), &h));
  CHECK(h.frames == 3 && c2DurationMs(h) == 60);
  CHECK(c2FrameOffset(0) == 8 && c2FrameOffset(2) == 20);
  CHECK(!parseC2Header(buf, sizeof(buf) - 1, &h));   // truncated
  buf[4] = 1;
  CHECK(!parseC2Header(buf, sizeof(buf), &h));       // unsupported mode
  buf[4] = 0;
  buf[0] = 'X';
  CHECK(!parseC2Header(buf, sizeof(buf), &h));       // bad magic
}

void test_adpcm_roundtrip() {
  AdpcmState enc, dec;
  double err = 0, sig = 0;
  for (int i = 0; i < 4000; ++i) {
    int16_t s = (int16_t)(12000 * sin(i * 2 * 3.14159265358979 * 440 / 8000.0));
    uint8_t n = adpcmEncodeSample(enc, s);
    int16_t r = adpcmDecodeNibble(dec, n);
    if (i > 100) { err += (double)(r - s) * (r - s); sig += (double)s * s; }
  }
  double snr = 10 * log10(sig / err);
  CHECK(snr > 20.0);   // IMA-ADPCM on a clean tone: > 20 dB
  uint8_t hdr[12] = {'A', 'D', 'P', '1', 0x40, 0x1F, 0, 0, 0x10, 0x27, 0, 0};
  uint16_t rate; uint32_t n;
  CHECK(parseAdpHeader(hdr, 12, &rate, &n) && rate == 8000 && n == 10000);
}

void test_number_entry() {
  NumberEntry e;
  CHECK(!e.push(0, 0));            // leading zero ignored
  CHECK(!e.push(2, 10));
  CHECK(!e.push(5, 20));
  CHECK(e.value() == 25 && e.active());
  CHECK(!e.timedOut(1000) && e.timedOut(1520));
  CHECK(e.commit(1025) == 25 && !e.active());
  e.push(9, 0); e.push(9, 1); e.push(9, 2);
  CHECK(e.push(9, 3));             // 4th digit auto-commits
  CHECK(e.commit(1025) == 1025);   // clamped
}

void test_t9() {
  CHECK(t9DigitFor('p') == 7 && t9DigitFor('Z') == 9 && t9DigitFor('-') == 0);
  CHECK(t9Matches("Pikachu", "7452"));
  CHECK(t9Matches("Mr. Mime", "6764"));       // punctuation skipped
  CHECK(!t9Matches("Bulbasaur", "7"));
  CHECK(t9Matches("anything", ""));
}

void test_audio_helpers() {
  CHECK(threeLevelDuty(0, 833, 100, 70) == 0);
  CHECK(threeLevelDuty(32767, 833, 100, 70) == 583);
  CHECK(threeLevelDuty(-32768, 833, 100, 70) == -583);
  CHECK(threeLevelDuty(16384, 833, 50, 70) > 0);
  int16_t z[64] = {0};
  CHECK(rmsLevel(z, 64) == 0);
  int16_t loud[64];
  for (int i = 0; i < 64; ++i) loud[i] = (i & 1) ? 30000 : -30000;
  CHECK(rmsLevel(loud, 64) == 255);
}

#ifdef UNITY_INCLUDE_CONFIG_H
void setUp() {}
void tearDown() {}
int main() {
  UNITY_BEGIN();
  RUN_TEST(test_keymap); RUN_TEST(test_debounce); RUN_TEST(test_ghost); RUN_TEST(test_battery);
  RUN_TEST(test_codec2_framing); RUN_TEST(test_adpcm_roundtrip); RUN_TEST(test_number_entry);
  RUN_TEST(test_t9); RUN_TEST(test_audio_helpers);
  return UNITY_END();
}
#else
int main() {
  test_keymap(); test_debounce(); test_ghost(); test_battery(); test_codec2_framing();
  test_adpcm_roundtrip(); test_number_entry(); test_t9(); test_audio_helpers();
  printf("%d passed, %d failed\n", g_pass, g_fail);
  return g_fail ? 1 : 0;
}
#endif
