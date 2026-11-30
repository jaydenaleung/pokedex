// Pokédex content on LittleFS, written by tools/build_flash.py (never committed to git).
//   /dex/index.bin   "DEX1" u16 count u16 0 | count x 64-byte records (see Record)
//   /dex/detail.bin  per entry: flavour \0 abilities \0 evo text \0 evo ids "1,2,3" \0 moves \0
//   /spr/NNNN.png    96 x 96 palette PNG     /cry/NNNN.adp  IMA-ADPCM     /voice/NNNN.c2  Codec2 2400
#pragma once
#include <Arduino.h>

namespace dex {

#pragma pack(push, 1)
struct Record {           // 64 bytes, little endian
  uint16_t id;
  char name[16];
  uint8_t type1, type2;   // index into typeName(); 0xFF = none
  uint16_t heightDm;
  uint16_t weightHg;
  uint8_t stats[6];       // HP ATK DEF SPA SPD SPE
  uint16_t detailLen;
  uint32_t detailOff;
  char genus[28];
};
#pragma pack(pop)
static_assert(sizeof(Record) == 64, "Record layout");

struct Detail {
  String flavor, abilities, evoText, evoIds, moves;
};

bool begin();                 // mount LittleFS, load the index into RAM (1025 x 64 B = 64 KB)
bool available();             // content image present?
int count();
const Record* byIndex(int i);
int indexOfId(int id);        // -1 if absent
int maxId();
bool loadDetail(const Record& r, Detail* out);
const char* typeName(uint8_t t);
uint32_t typeColor(uint8_t t);   // 0xRRGGBB chip colour
String spritePath(int id);    // "L:/spr/0025.png" (LVGL drive letter)
String cryPath(int id);
String voicePath(int id);

// Registered / caught tracker, stored in NVS
bool isRegistered(int id);
void setRegistered(int id, bool on);
int registeredCount();

}  // namespace dex
