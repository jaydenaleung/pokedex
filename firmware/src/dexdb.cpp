#include "dexdb.h"

#include <LittleFS.h>
#include <Preferences.h>

namespace {
dex::Record* recs = nullptr;
int n = 0, maxid = 0;
bool ok = false;
uint8_t reg[129] = {};    // 1025+ bits
Preferences prefs;

const char* kTypes[18] = {"Normal", "Fire",   "Water",  "Electric", "Grass", "Ice",
                          "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug",
                          "Rock",   "Ghost",  "Dragon", "Dark",     "Steel", "Fairy"};
const uint32_t kColors[18] = {0xA8A878, 0xF08030, 0x6890F0, 0xF8D030, 0x78C850, 0x98D8D8,
                              0xC03028, 0xA040A0, 0xE0C068, 0xA890F0, 0xF85888, 0xA8B820,
                              0xB8A038, 0x705898, 0x7038F8, 0x705848, 0xB8B8D0, 0xEE99AC};

String pad4(int id) {
  char b[8];
  snprintf(b, sizeof(b), "%04d", id);
  return String(b);
}
}  // namespace

namespace dex {

bool begin() {
  prefs.begin("dex", false);
  prefs.getBytes("reg", reg, sizeof(reg));
  if (!LittleFS.begin(false, "/littlefs", 10, "spiffs")) return false;
  File f = LittleFS.open("/dex/index.bin", "r");
  if (!f) return false;
  char magic[4];
  uint16_t cnt = 0, rsv = 0;
  if (f.read((uint8_t*)magic, 4) != 4 || memcmp(magic, "DEX1", 4) != 0) return false;
  f.read((uint8_t*)&cnt, 2);
  f.read((uint8_t*)&rsv, 2);
  if (cnt == 0 || cnt > 1100) return false;
  recs = (Record*)malloc(sizeof(Record) * cnt);
  if (!recs) return false;
  if (f.read((uint8_t*)recs, sizeof(Record) * cnt) != sizeof(Record) * cnt) return false;
  n = cnt;
  for (int i = 0; i < n; ++i) {
    recs[i].name[15] = 0;
    recs[i].genus[27] = 0;
    if (recs[i].id > maxid) maxid = recs[i].id;
  }
  ok = true;
  return true;
}

bool available() { return ok; }
int count() { return n; }
int maxId() { return maxid; }
const Record* byIndex(int i) { return (i >= 0 && i < n) ? &recs[i] : nullptr; }

int indexOfId(int id) {
  int lo = 0, hi = n - 1;   // index.bin is sorted by id
  while (lo <= hi) {
    int m = (lo + hi) / 2;
    if (recs[m].id == id) return m;
    if (recs[m].id < id) lo = m + 1; else hi = m - 1;
  }
  return -1;
}

bool loadDetail(const Record& r, Detail* d) {
  File f = LittleFS.open("/dex/detail.bin", "r");
  if (!f || !f.seek(r.detailOff)) return false;
  String* parts[5] = {&d->flavor, &d->abilities, &d->evoText, &d->evoIds, &d->moves};
  int k = 0;
  String cur;
  cur.reserve(256);
  for (uint32_t i = 0; i < r.detailLen && k < 5; ++i) {
    int c = f.read();
    if (c < 0) break;
    if (c == 0) { *parts[k++] = cur; cur = ""; } else cur += (char)c;
  }
  return k == 5;
}

const char* typeName(uint8_t t) { return t < 18 ? kTypes[t] : ""; }
uint32_t typeColor(uint8_t t) { return t < 18 ? kColors[t] : 0x404040; }
String spritePath(int id) { return "L:/spr/" + pad4(id) + ".png"; }
String cryPath(int id) { return "/cry/" + pad4(id) + ".adp"; }
String voicePath(int id) { return "/voice/" + pad4(id) + ".c2"; }

bool isRegistered(int id) { return id > 0 && id < 1032 && (reg[id >> 3] >> (id & 7) & 1); }

void setRegistered(int id, bool on) {
  if (id <= 0 || id >= 1032) return;
  if (on) reg[id >> 3] |= 1 << (id & 7); else reg[id >> 3] &= ~(1 << (id & 7));
  prefs.putBytes("reg", reg, sizeof(reg));
}

int registeredCount() {
  int c = 0;
  for (uint8_t b : reg) c += __builtin_popcount(b);
  return c;
}

}  // namespace dex
