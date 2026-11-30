#include "pokecore.h"

#include <math.h>
#include <string.h>

namespace pc {

// ---------------------------------------------------------------- keys
static const Key kMap[kRows][kCols] = {
    {K_1, K_2, K_3, K_4, K_5},
    {K_6, K_7, K_8, K_9, K_0},
    {K_BACK, K_OK, K_MODE, K_SEARCH, K_NONE},
    {K_UP, K_DOWN, K_LEFT, K_RIGHT, K_NONE},
    {K_A, K_VOICE, K_REG, K_MENU, K_NONE},
};

Key keyAt(int row, int col) {
  if (row < 0 || row >= kRows || col < 0 || col >= kCols) return K_NONE;
  return kMap[row][col];
}

const char* keyName(Key k) {
  static const char* names[K_COUNT] = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "BACK",
                                       "OK", "MODE", "SEARCH", "UP", "DOWN", "LEFT", "RIGHT",
                                       "A", "VOICE", "REG", "MENU"};
  return k < K_COUNT ? names[k] : "?";
}

int keyDigit(Key k) {
  if (k >= K_1 && k <= K_9) return 1 + (k - K_1);
  if (k == K_0) return 0;
  return -1;
}

bool hasGhostPattern(const uint8_t raw[kRows]) {
  // Ghosting needs two rows that share >= 2 pressed columns... in a diode-free matrix a
  // phantom 4th key appears when 3 corners of a rectangle are pressed. Detect any pair of
  // rows whose column sets intersect in >= 1 column while one row has >= 2 columns pressed
  // and the other row shares one of them: the minimal 3-corner condition.
  for (int a = 0; a < kRows; ++a)
    for (int b = a + 1; b < kRows; ++b) {
      uint8_t common = raw[a] & raw[b];
      if (!common) continue;
      uint8_t onlyA = raw[a] & ~raw[b], onlyB = raw[b] & ~raw[a];
      if (onlyA || onlyB || (common & (common - 1))) return true;
    }
  return false;
}

void MatrixDecoder::reset() {
  memset(stable_, 0, sizeof(stable_));
  memset(count_, 0, sizeof(count_));
  ghost_ = false;
}

int MatrixDecoder::scan(const uint8_t raw[kRows], KeyEvent* out, int maxOut) {
  ghost_ = hasGhostPattern(raw);
  int n = 0;
  for (int r = 0; r < kRows; ++r)
    for (int c = 0; c < kCols; ++c) {
      Key k = kMap[r][c];
      if (k == K_NONE) continue;
      bool now = (raw[r] >> c) & 1;
      // While a ghost pattern is present, keys can only be released, never newly pressed.
      if (ghost_ && now && !stable_[k]) now = false;
      if (now == stable_[k]) {
        count_[k] = 0;
        continue;
      }
      if (++count_[k] >= debounce_) {
        stable_[k] = now;
        count_[k] = 0;
        if (n < maxOut) out[n++] = KeyEvent{k, now};
      }
    }
  return n;
}

// ---------------------------------------------------------------- battery
float packVoltsFromAdcMv(float adcMv) { return adcMv * kDividerRatio / 1000.0f; }

// Alkaline AA under light load, per cell (V) -> remaining capacity (%). Typical datasheet curve.
static const float kCellV[] = {1.55f, 1.45f, 1.38f, 1.32f, 1.27f, 1.22f, 1.17f, 1.12f, 1.05f, 0.95f, 0.90f};
static const int kCellPct[] = {100, 90, 80, 70, 60, 50, 40, 30, 20, 8, 0};

int batteryPercent(float packVolts) {
  float v = packVolts / 4.0f;
  const int n = sizeof(kCellV) / sizeof(kCellV[0]);
  if (v >= kCellV[0]) return 100;
  if (v <= kCellV[n - 1]) return 0;
  for (int i = 1; i < n; ++i)
    if (v >= kCellV[i]) {
      float t = (v - kCellV[i]) / (kCellV[i - 1] - kCellV[i]);
      return (int)lroundf(kCellPct[i] + t * (kCellPct[i - 1] - kCellPct[i]));
    }
  return 0;
}

BattState batteryState(float packVolts) {
  if (packVolts > 6.9f) return BattState::USB;   // impossible for 4 x AA: USB-powered reading
  if (packVolts < kCutoffVolts) return BattState::CUTOFF;
  if (packVolts < kWarnVolts) return BattState::WARN;
  return BattState::OK;
}

// ---------------------------------------------------------------- codec2 framing
bool parseC2Header(const uint8_t* b, size_t len, C2Header* out) {
  if (len < kC2HeaderBytes || memcmp(b, "C2V1", 4) != 0) return false;
  out->mode = b[4];
  out->frames = (uint16_t)(b[6] | (b[7] << 8));
  if (out->mode != 0) return false;   // only 2400 bit/s supported
  return len >= kC2HeaderBytes + (size_t)out->frames * kC2FrameBytes;
}

size_t c2FrameOffset(uint16_t i) { return kC2HeaderBytes + (size_t)i * kC2FrameBytes; }
uint32_t c2DurationMs(const C2Header& h) { return (uint32_t)h.frames * 20u; }

// ---------------------------------------------------------------- IMA ADPCM
static const int16_t kStep[89] = {
    7,     8,     9,     10,    11,    12,    13,    14,    16,    17,    19,    21,    23,
    25,    28,    31,    34,    37,    41,    45,    50,    55,    60,    66,    73,    80,
    88,    97,    107,   118,   130,   143,   157,   173,   190,   209,   230,   253,   279,
    307,   337,   371,   408,   449,   494,   544,   598,   658,   724,   796,   876,   963,
    1060,  1166,  1282,  1411,  1552,  1707,  1878,  2066,  2272,  2499,  2749,  3024,  3327,
    3660,  4026,  4428,  4871,  5358,  5894,  6484,  7132,  7845,  8630,  9493,  10442, 11487,
    12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767};
static const int8_t kIdx[16] = {-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8};

int16_t adpcmDecodeNibble(AdpcmState& st, uint8_t nib) {
  int step = kStep[st.index];
  int diff = step >> 3;
  if (nib & 4) diff += step;
  if (nib & 2) diff += step >> 1;
  if (nib & 1) diff += step >> 2;
  int p = st.predictor + ((nib & 8) ? -diff : diff);
  if (p > 32767) p = 32767;
  if (p < -32768) p = -32768;
  st.predictor = (int16_t)p;
  int idx = st.index + kIdx[nib & 15];
  st.index = (int8_t)(idx < 0 ? 0 : idx > 88 ? 88 : idx);
  return st.predictor;
}

uint8_t adpcmEncodeSample(AdpcmState& st, int16_t sample) {
  int step = kStep[st.index];
  int diff = sample - st.predictor;
  uint8_t nib = 0;
  if (diff < 0) { nib = 8; diff = -diff; }
  if (diff >= step) { nib |= 4; diff -= step; }
  if (diff >= step >> 1) { nib |= 2; diff -= step >> 1; }
  if (diff >= step >> 2) { nib |= 1; }
  adpcmDecodeNibble(st, nib);   // keep encoder and decoder states identical
  return nib;
}

bool parseAdpHeader(const uint8_t* b, size_t len, uint16_t* rate, uint32_t* samples) {
  if (len < kAdpHeaderBytes || memcmp(b, "ADP1", 4) != 0) return false;
  *rate = (uint16_t)(b[4] | (b[5] << 8));
  *samples = (uint32_t)b[8] | ((uint32_t)b[9] << 8) | ((uint32_t)b[10] << 16) | ((uint32_t)b[11] << 24);
  return *rate >= 4000 && *rate <= 22050;
}

// ---------------------------------------------------------------- number entry
bool NumberEntry::push(int digit, uint32_t nowMs) {
  if (digit < 0 || digit > 9) return false;
  if (len_ == 0 && digit == 0) { lastMs_ = nowMs; return false; }   // ignore leading zeros
  value_ = value_ * 10 + digit;
  ++len_;
  lastMs_ = nowMs;
  return len_ >= 4;
}

int NumberEntry::commit(int maxId) {
  int v = value_;
  clear();
  if (v <= 0) return 0;
  return v > maxId ? maxId : v;
}

// ---------------------------------------------------------------- T9
int t9DigitFor(char c) {
  if (c >= 'A' && c <= 'Z') c = (char)(c - 'A' + 'a');
  if (c < 'a' || c > 'z') return 0;
  static const char* groups[] = {"abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz"};
  for (int d = 0; d < 8; ++d)
    if (strchr(groups[d], c)) return d + 2;
  return 0;
}

bool t9Matches(const char* name, const char* digits) {
  if (!digits || !*digits) return true;
  const char* p = name;
  for (const char* d = digits; *d; ++d) {
    while (*p && t9DigitFor(*p) == 0) ++p;   // skip spaces, dashes, symbols
    if (!*p || t9DigitFor(*p) != *d - '0') return false;
    ++p;
  }
  return true;
}

// ---------------------------------------------------------------- audio helpers
int32_t threeLevelDuty(int16_t s, uint32_t period, uint8_t vol, uint8_t maxPct) {
  int64_t d = (int64_t)s * vol / 100;            // volume
  d = d * (int64_t)period * maxPct / 100 / 32768;  // scale to ticks, cap duty
  int32_t lim = (int32_t)(period * maxPct / 100);
  if (d > lim) d = lim;
  if (d < -lim) d = -lim;
  return (int32_t)d;
}

uint8_t rmsLevel(const int16_t* s, size_t n) {
  if (!n) return 0;
  double acc = 0;
  for (size_t i = 0; i < n; ++i) acc += (double)s[i] * s[i];
  double r = sqrt(acc / n) / 32768.0 * 4.0;   // speech RMS ~ -12 dBFS -> mid scale
  int v = (int)(r * 255.0);
  return (uint8_t)(v > 255 ? 255 : v);
}

}  // namespace pc
