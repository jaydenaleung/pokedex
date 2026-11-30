// pokecore — hardware-independent logic for the Pokédex firmware.
// Everything here compiles on the host (tests in firmware/test) and on the ESP32-S3.
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace pc {

// ---------------------------------------------------------------- keys
// PROJECT_SPEC §3.1: 5 rows (outputs) x 5 columns (inputs, pulled up, active low).
enum Key : uint8_t {
  K_1, K_2, K_3, K_4, K_5,            // R0  (cover)
  K_6, K_7, K_8, K_9, K_0,            // R1  (cover)
  K_BACK, K_OK, K_MODE, K_SEARCH,     // R2  (cover: white L/R, dark 1/2)
  K_UP, K_DOWN, K_LEFT, K_RIGHT,      // R3  (main D-pad)
  K_A, K_VOICE, K_REG, K_MENU,        // R4  (main)
  K_COUNT,
  K_NONE = 0xFF
};
constexpr int kRows = 5, kCols = 5;
// key at (row, col) or K_NONE for unused positions
Key keyAt(int row, int col);
const char* keyName(Key k);
// digit value for K_0..K_9, -1 otherwise
int keyDigit(Key k);

struct KeyEvent { Key key; bool pressed; };

// Debounced, ghost-masked matrix decoder. Feed one raw scan per tick (1 kHz).
// raw[r] bit c = 1 when (row r, col c) reads pressed.
class MatrixDecoder {
 public:
  explicit MatrixDecoder(uint8_t debounceTicks = 20) : debounce_(debounceTicks) {}
  // Returns number of events written to out (max maxOut).
  int scan(const uint8_t raw[kRows], KeyEvent* out, int maxOut);
  bool isDown(Key k) const { return k < K_COUNT && stable_[k]; }
  // true if the last raw scan contained a ghost pattern (3 corners of a rectangle)
  bool ghostSeen() const { return ghost_; }
  void reset();

 private:
  uint8_t debounce_;
  bool stable_[K_COUNT] = {};
  uint8_t count_[K_COUNT] = {};
  bool ghost_ = false;
};
// True if `raw` contains >=3 corners of any rectangle (diode-free matrix ambiguity).
bool hasGhostPattern(const uint8_t raw[kRows]);

// ---------------------------------------------------------------- battery
// 4 x AA alkaline, pack voltage under ~65 mA load (PROJECT_SPEC §2.3/§2.4).
constexpr float kDividerRatio = (1000.0f + 470.0f) / 470.0f;   // 1 M / 470 k
constexpr float kWarnVolts = 4.4f;
constexpr float kCutoffVolts = 3.6f;
float packVoltsFromAdcMv(float adcMv);
// 0..100 % remaining from pack voltage (monotonic, linear between table points)
int batteryPercent(float packVolts);
enum class BattState : uint8_t { OK, WARN, CUTOFF, USB };
BattState batteryState(float packVolts);

// ---------------------------------------------------------------- codec2 voice file
// File layout written by tools/build_flash.py:
//   "C2V1" | u8 mode (2400 -> 0) | u8 reserved | u16 frames (LE) | frames * 6 bytes
struct C2Header { uint8_t mode; uint16_t frames; };
constexpr size_t kC2HeaderBytes = 8;
constexpr size_t kC2FrameBytes = 6;          // 48 bits per 20 ms at 2400 bit/s
constexpr int kC2SamplesPerFrame = 160;      // 20 ms at 8 kHz
bool parseC2Header(const uint8_t* buf, size_t len, C2Header* out);
size_t c2FrameOffset(uint16_t frameIndex);
uint32_t c2DurationMs(const C2Header& h);

// ---------------------------------------------------------------- IMA ADPCM (cries)
// File: "ADP1" | u16 sampleRate | u16 reserved | u32 samples | 4-bit nibbles, low nibble first
struct AdpcmState { int16_t predictor = 0; int8_t index = 0; };
int16_t adpcmDecodeNibble(AdpcmState& st, uint8_t nibble);
uint8_t adpcmEncodeSample(AdpcmState& st, int16_t sample);   // for tests / tools parity
constexpr size_t kAdpHeaderBytes = 12;
bool parseAdpHeader(const uint8_t* buf, size_t len, uint16_t* rate, uint32_t* samples);

// ---------------------------------------------------------------- number entry
// Keypad jump: digits accumulate; commit on OK, 4th digit, or timeout.
class NumberEntry {
 public:
  void clear() { len_ = 0; value_ = 0; lastMs_ = 0; }
  // returns true when the entry auto-commits (4th digit)
  bool push(int digit, uint32_t nowMs);
  bool active() const { return len_ > 0; }
  bool timedOut(uint32_t nowMs, uint32_t timeoutMs = 1500) const { return len_ && nowMs - lastMs_ >= timeoutMs; }
  int value() const { return value_; }
  int length() const { return len_; }
  // clamps to 1..maxId; returns 0 if nothing typed
  int commit(int maxId);
 private:
  int len_ = 0, value_ = 0;
  uint32_t lastMs_ = 0;
};

// ---------------------------------------------------------------- T9 search
// Digit for a letter on the classic phone keypad ('a'->2 ... 'z'->9), 0 for others.
int t9DigitFor(char c);
// true if `name` matches the digit sequence as a prefix (case-insensitive, ignores non-letters)
bool t9Matches(const char* name, const char* digits);

// ---------------------------------------------------------------- audio helpers
// 3-level (class-BD) duty for one sample: returns +/- duty in [-maxTicks, maxTicks]
int32_t threeLevelDuty(int16_t sample, uint32_t periodTicks, uint8_t volumePct, uint8_t maxDutyPct);
// RMS of a block of samples normalised to 0..255
uint8_t rmsLevel(const int16_t* s, size_t n);

}  // namespace pc
