// LVGL 9 UI per PROJECT_SPEC §6: INDEX (2 x 2), ENTRY tabs INFO / STATS / MOVES / EVO, keypad jump
// overlay, T9 search, MENU, Registered toggle (NVS). Anime-styled: black glass, cyan/green accents.
#include "ui.h"

#include <Preferences.h>
#include <algorithm>
#include <vector>
#include <lvgl.h>

#include "dexdb.h"
#include "hw.h"

namespace {
using namespace pc;

enum class Screen : uint8_t { NODATA, INDEX, ENTRY, SEARCH, MENU };
enum Tab : uint8_t { T_INFO, T_STATS, T_MOVES, T_EVO, T_COUNT };
const char* kTabNames[T_COUNT] = {"INFO", "STATS", "MOVES", "EVO"};

const lv_color_t CYAN = lv_color_hex(0x3FE0F0), GREEN = lv_color_hex(0x7CFF9A), DIM = lv_color_hex(0x2A3A40),
                 BG = lv_color_hex(0x05080A), TEXT = lv_color_hex(0xDDF6FA), RED = lv_color_hex(0xFF4040);

ui::Settings cfg;
Preferences prefs;
Screen screen = Screen::NODATA;
std::vector<int> view;        // indices into dex records after filter / sort
int cursor = 0;               // position in `view`
int entryIdx = -1;            // record index shown in ENTRY
Tab tab = T_INFO;
bool isSpeaking = false;
NumberEntry number;
String t9;
std::vector<int> t9hits;
int t9sel = 0, menuSel = 0;

lv_obj_t *scrIndex, *scrEntry, *scrSearch, *scrMenu, *scrNoData;
lv_obj_t* cards[4];
lv_obj_t *cardImg[4], *cardNum[4], *cardName[4], *cardReg[4];
lv_obj_t *hdrIndex, *battLbl;
lv_obj_t *eNum, *eName, *eType[2], *eImg, *eReg, *eTabs[T_COUNT], *eBody, *eWave[16];
lv_obj_t *kpad, *kpadLbl;
lv_obj_t *sDigits, *sList;
lv_obj_t *mList;
lv_obj_t *lowBatt;

// ---------------------------------------------------------------- helpers
lv_obj_t* panel(lv_obj_t* parent, int x, int y, int w, int h, lv_color_t border) {
  lv_obj_t* o = lv_obj_create(parent);
  lv_obj_remove_style_all(o);
  lv_obj_set_pos(o, x, y);
  lv_obj_set_size(o, w, h);
  lv_obj_set_style_bg_color(o, lv_color_hex(0x0B1418), 0);
  lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
  lv_obj_set_style_border_color(o, border, 0);
  lv_obj_set_style_border_width(o, 1, 0);
  lv_obj_set_style_radius(o, 6, 0);
  lv_obj_set_style_pad_all(o, 4, 0);
  lv_obj_clear_flag(o, LV_OBJ_FLAG_SCROLLABLE);
  return o;
}

lv_obj_t* label(lv_obj_t* parent, const lv_font_t* f, lv_color_t c, int x, int y, const char* txt = "") {
  lv_obj_t* l = lv_label_create(parent);
  lv_obj_set_style_text_font(l, f, 0);
  lv_obj_set_style_text_color(l, c, 0);
  lv_obj_set_pos(l, x, y);
  lv_label_set_text(l, txt);
  return l;
}

lv_obj_t* newScreen() {
  lv_obj_t* s = lv_obj_create(nullptr);
  lv_obj_set_style_bg_color(s, BG, 0);
  lv_obj_clear_flag(s, LV_OBJ_FLAG_SCROLLABLE);
  return s;
}

void typeChip(lv_obj_t* chip, uint8_t t) {
  if (t == 0xFF) { lv_obj_add_flag(chip, LV_OBJ_FLAG_HIDDEN); return; }
  lv_obj_clear_flag(chip, LV_OBJ_FLAG_HIDDEN);
  lv_obj_set_style_bg_color(chip, lv_color_hex(dex::typeColor(t)), 0);
  lv_label_set_text(lv_obj_get_child(chip, 0), dex::typeName(t));
}

lv_obj_t* makeChip(lv_obj_t* parent, int x, int y) {
  lv_obj_t* c = lv_obj_create(parent);
  lv_obj_remove_style_all(c);
  lv_obj_set_pos(c, x, y);
  lv_obj_set_size(c, 66, 18);
  lv_obj_set_style_radius(c, 9, 0);
  lv_obj_set_style_bg_opa(c, LV_OPA_COVER, 0);
  lv_obj_t* l = lv_label_create(c);
  lv_obj_set_style_text_font(l, &lv_font_montserrat_12, 0);
  lv_obj_set_style_text_color(l, lv_color_white(), 0);
  lv_obj_center(l);
  return c;
}

void loadSettings() {
  prefs.begin("cfg", false);
  cfg.volume = prefs.getUChar("vol", cfg.volume);
  cfg.backlight = prefs.getUChar("bl", cfg.backlight);
  cfg.ledBrightness = prefs.getUChar("led", cfg.ledBrightness);
  cfg.sleepSec = prefs.getUShort("sleep", cfg.sleepSec);
  cfg.registeredOnly = prefs.getBool("regonly", false);
  cfg.sortByName = prefs.getBool("byname", false);
}

void saveSettings() {
  prefs.putUChar("vol", cfg.volume);
  prefs.putUChar("bl", cfg.backlight);
  prefs.putUChar("led", cfg.ledBrightness);
  prefs.putUShort("sleep", cfg.sleepSec);
  prefs.putBool("regonly", cfg.registeredOnly);
  prefs.putBool("byname", cfg.sortByName);
  audio::setVolume(cfg.volume);
  display::setBacklight(cfg.backlight);
  leds::setBrightness(cfg.ledBrightness);
}

void rebuildView() {
  view.clear();
  for (int i = 0; i < dex::count(); ++i)
    if (!cfg.registeredOnly || dex::isRegistered(dex::byIndex(i)->id)) view.push_back(i);
  if (cfg.sortByName)
    std::sort(view.begin(), view.end(),
              [](int a, int b) { return strcasecmp(dex::byIndex(a)->name, dex::byIndex(b)->name) < 0; });
  if (cursor >= (int)view.size()) cursor = view.empty() ? 0 : (int)view.size() - 1;
}

// ---------------------------------------------------------------- INDEX
void drawIndex() {
  int page = cursor / 4 * 4;
  char b[48];
  snprintf(b, sizeof(b), "INDEX  %d / %d   %s", view.empty() ? 0 : cursor + 1, (int)view.size(),
           cfg.registeredOnly ? "[REG]" : "");
  lv_label_set_text(hdrIndex, b);
  for (int k = 0; k < 4; ++k) {
    int vi = page + k;
    if (vi >= (int)view.size()) { lv_obj_add_flag(cards[k], LV_OBJ_FLAG_HIDDEN); continue; }
    lv_obj_clear_flag(cards[k], LV_OBJ_FLAG_HIDDEN);
    const dex::Record* r = dex::byIndex(view[vi]);
    snprintf(b, sizeof(b), "No.%03d", r->id);
    lv_label_set_text(cardNum[k], b);
    lv_label_set_text(cardName[k], r->name);
    lv_label_set_text(cardReg[k], dex::isRegistered(r->id) ? LV_SYMBOL_OK : "");
    lv_image_set_src(cardImg[k], dex::spritePath(r->id).c_str());
    lv_obj_set_style_border_color(cards[k], vi == cursor ? GREEN : DIM, 0);
    lv_obj_set_style_border_width(cards[k], vi == cursor ? 2 : 1, 0);
  }
}

void buildIndex() {
  scrIndex = newScreen();
  hdrIndex = label(scrIndex, &lv_font_montserrat_14, CYAN, 8, 4);
  battLbl = label(scrIndex, &lv_font_montserrat_12, TEXT, 262, 6);
  for (int k = 0; k < 4; ++k) {
    int x = 6 + (k % 2) * 156, y = 26 + (k / 2) * 106;
    cards[k] = panel(scrIndex, x, y, 152, 102, DIM);
    cardImg[k] = lv_image_create(cards[k]);
    lv_obj_set_pos(cardImg[k], 0, 0);
    lv_obj_set_size(cardImg[k], 92, 92);
    cardNum[k] = label(cards[k], &lv_font_montserrat_12, CYAN, 92, 4);
    cardName[k] = label(cards[k], &lv_font_montserrat_12, TEXT, 92, 24);
    lv_obj_set_width(cardName[k], 56);
    lv_label_set_long_mode(cardName[k], LV_LABEL_LONG_DOT);
    cardReg[k] = label(cards[k], &lv_font_montserrat_14, GREEN, 124, 72);
  }
}

// ---------------------------------------------------------------- ENTRY
dex::Detail detail;

void drawTab() {
  for (int t = 0; t < T_COUNT; ++t) {
    lv_obj_set_style_text_color(eTabs[t], t == tab ? BG : CYAN, 0);
    lv_obj_set_style_bg_opa(eTabs[t], t == tab ? LV_OPA_COVER : LV_OPA_TRANSP, 0);
  }
  lv_obj_clean(eBody);
  lv_obj_scroll_to_y(eBody, 0, LV_ANIM_OFF);
  const dex::Record* r = dex::byIndex(entryIdx);
  if (!r) return;
  char b[160];
  if (tab == T_INFO) {
    snprintf(b, sizeof(b), "%s\nHT %.1f m   WT %.1f kg\nAbility: %s", r->genus, r->heightDm / 10.0, r->weightHg / 10.0,
             detail.abilities.c_str());
    lv_obj_t* l = label(eBody, &lv_font_montserrat_12, GREEN, 0, 0, b);
    lv_obj_set_width(l, 186);
    lv_obj_t* f = label(eBody, &lv_font_montserrat_12, TEXT, 0, 52, detail.flavor.c_str());
    lv_obj_set_width(f, 186);
    lv_label_set_long_mode(f, LV_LABEL_LONG_WRAP);
  } else if (tab == T_STATS) {
    static const char* names[6] = {"HP", "ATK", "DEF", "SpA", "SpD", "SPE"};
    for (int s = 0; s < 6; ++s) {
      snprintf(b, sizeof(b), "%-3s %3d", names[s], r->stats[s]);
      label(eBody, &lv_font_montserrat_12, TEXT, 0, s * 22, b);
      lv_obj_t* bar = lv_bar_create(eBody);
      lv_obj_set_pos(bar, 64, s * 22 + 3);
      lv_obj_set_size(bar, 118, 10);
      lv_bar_set_range(bar, 0, 180);
      lv_bar_set_value(bar, r->stats[s], LV_ANIM_ON);
      lv_obj_set_style_bg_color(bar, DIM, 0);
      lv_obj_set_style_bg_color(bar, r->stats[s] >= 100 ? GREEN : CYAN, LV_PART_INDICATOR);
    }
    int total = 0;
    for (int s = 0; s < 6; ++s) total += r->stats[s];
    snprintf(b, sizeof(b), "TOTAL %d", total);
    label(eBody, &lv_font_montserrat_12, GREEN, 0, 134, b);
  } else if (tab == T_MOVES) {
    lv_obj_t* l = label(eBody, &lv_font_montserrat_12, TEXT, 0, 0, detail.moves.length() ? detail.moves.c_str() : "-");
    lv_obj_set_width(l, 186);
  } else {
    lv_obj_t* l = label(eBody, &lv_font_montserrat_12, GREEN, 0, 0, detail.evoText.length() ? detail.evoText.c_str() : "Does not evolve");
    lv_obj_set_width(l, 186);
    lv_label_set_long_mode(l, LV_LABEL_LONG_WRAP);
    label(eBody, &lv_font_montserrat_12, DIM, 0, 120, "OK on a number key: jump");
  }
}

void drawEntry() {
  const dex::Record* r = dex::byIndex(entryIdx);
  if (!r) return;
  dex::loadDetail(*r, &detail);
  char b[24];
  snprintf(b, sizeof(b), "No.%03d", r->id);
  lv_label_set_text(eNum, b);
  lv_label_set_text(eName, r->name);
  typeChip(eType[0], r->type1);
  typeChip(eType[1], r->type2);
  lv_image_set_src(eImg, dex::spritePath(r->id).c_str());
  lv_label_set_text(eReg, dex::isRegistered(r->id) ? LV_SYMBOL_OK " REGISTERED" : "");
  drawTab();
}

void buildEntry() {
  scrEntry = newScreen();
  eNum = label(scrEntry, &lv_font_montserrat_14, CYAN, 8, 4);
  eName = label(scrEntry, &lv_font_montserrat_20, TEXT, 70, 1);
  eType[0] = makeChip(scrEntry, 178, 4);
  eType[1] = makeChip(scrEntry, 248, 4);
  lv_obj_t* left = panel(scrEntry, 6, 28, 110, 206, DIM);
  eImg = lv_image_create(left);
  lv_obj_set_pos(eImg, 2, 2);
  lv_obj_set_size(eImg, 96, 96);
  eReg = label(left, &lv_font_montserrat_12, GREEN, 0, 104);
  for (int i = 0; i < 16; ++i) {   // voice waveform bars (anime "talking" display)
    eWave[i] = lv_obj_create(left);
    lv_obj_remove_style_all(eWave[i]);
    lv_obj_set_style_bg_color(eWave[i], GREEN, 0);
    lv_obj_set_style_bg_opa(eWave[i], LV_OPA_COVER, 0);
    lv_obj_set_size(eWave[i], 4, 2);
    lv_obj_set_pos(eWave[i], 4 + i * 6, 170);
  }
  for (int t = 0; t < T_COUNT; ++t) {
    eTabs[t] = label(scrEntry, &lv_font_montserrat_12, CYAN, 122 + t * 49, 30, kTabNames[t]);
    lv_obj_set_style_bg_color(eTabs[t], CYAN, 0);
    lv_obj_set_style_pad_hor(eTabs[t], 4, 0);
    lv_obj_set_style_radius(eTabs[t], 3, 0);
  }
  eBody = panel(scrEntry, 120, 50, 194, 184, CYAN);
  lv_obj_add_flag(eBody, LV_OBJ_FLAG_SCROLLABLE);
}

// ---------------------------------------------------------------- SEARCH (T9)
void drawSearch() {
  lv_label_set_text_fmt(sDigits, "T9  %s_", t9.c_str());
  t9hits.clear();
  for (int i = 0; i < dex::count() && t9hits.size() < 8; ++i)
    if (pc::t9Matches(dex::byIndex(i)->name, t9.c_str())) t9hits.push_back(i);
  if (t9sel >= (int)t9hits.size()) t9sel = 0;
  String s;
  for (size_t k = 0; k < t9hits.size(); ++k) {
    const dex::Record* r = dex::byIndex(t9hits[k]);
    char b[40];
    snprintf(b, sizeof(b), "%s %03d  %s\n", (int)k == t9sel ? LV_SYMBOL_RIGHT : "  ", r->id, r->name);
    s += b;
  }
  lv_label_set_text(sList, t9hits.empty() ? "no match" : s.c_str());
}

void buildSearch() {
  scrSearch = newScreen();
  label(scrSearch, &lv_font_montserrat_14, CYAN, 8, 4, "SEARCH  (2-9 letters, BACK deletes)");
  sDigits = label(scrSearch, &lv_font_montserrat_28, GREEN, 12, 28);
  lv_obj_t* p = panel(scrSearch, 6, 70, 308, 164, CYAN);
  sList = label(p, &lv_font_montserrat_14, TEXT, 4, 2);
}

// ---------------------------------------------------------------- MENU
const char* kMenu[] = {"Filter", "Sort", "Random entry", "Volume", "Brightness", "LED level", "Sleep after", "Battery", "Registered"};
constexpr int kMenuN = sizeof(kMenu) / sizeof(kMenu[0]);

void drawMenu() {
  String s;
  char b[64];
  for (int i = 0; i < kMenuN; ++i) {
    char v[32] = "";
    switch (i) {
      case 0: strcpy(v, cfg.registeredOnly ? "Registered" : "All"); break;
      case 1: strcpy(v, cfg.sortByName ? "Name" : "Number"); break;
      case 2: strcpy(v, "OK"); break;
      case 3: snprintf(v, sizeof(v), "%d %%", cfg.volume); break;
      case 4: snprintf(v, sizeof(v), "%d %%", cfg.backlight); break;
      case 5: snprintf(v, sizeof(v), "%d %%", cfg.ledBrightness); break;
      case 6: snprintf(v, sizeof(v), "%d s", cfg.sleepSec); break;
      case 7: snprintf(v, sizeof(v), "%.2f V  %d %%", power::packVolts(), power::percent()); break;
      case 8: snprintf(v, sizeof(v), "%d / %d", dex::registeredCount(), dex::count()); break;
    }
    snprintf(b, sizeof(b), "%s %-14s %s\n", i == menuSel ? LV_SYMBOL_RIGHT : "  ", kMenu[i], v);
    s += b;
  }
  lv_label_set_text(mList, s.c_str());
}

void buildMenu() {
  scrMenu = newScreen();
  label(scrMenu, &lv_font_montserrat_14, CYAN, 8, 4, "MENU   UP/DOWN select  LEFT/RIGHT change");
  lv_obj_t* p = panel(scrMenu, 6, 26, 308, 208, CYAN);
  mList = label(p, &lv_font_montserrat_14, TEXT, 4, 2);
}

void menuAdjust(int dir) {
  auto clampStep = [](uint8_t v, int d, int lo, int hi) { int n = v + d * 10; return (uint8_t)(n < lo ? lo : n > hi ? hi : n); };
  static const uint16_t sleeps[] = {30, 60, 90, 180, 300};
  switch (menuSel) {
    case 0: cfg.registeredOnly = !cfg.registeredOnly; rebuildView(); break;
    case 1: cfg.sortByName = !cfg.sortByName; rebuildView(); break;
    case 3: cfg.volume = clampStep(cfg.volume, dir, 0, 100); audio::setVolume(cfg.volume); audio::beep(880, 60); break;
    case 4: cfg.backlight = clampStep(cfg.backlight, dir, 10, 100); display::setBacklight(cfg.backlight); break;
    case 5: cfg.ledBrightness = clampStep(cfg.ledBrightness, dir, 0, 100); leds::setBrightness(cfg.ledBrightness); break;
    case 6: {
      int k = 0;
      while (k < 4 && sleeps[k] < cfg.sleepSec) ++k;
      k = constrain(k + dir, 0, 4);
      cfg.sleepSec = sleeps[k];
      break;
    }
    default: break;
  }
  saveSettings();
  drawMenu();
}

// ---------------------------------------------------------------- keypad overlay
void showKeypad() {
  char b[16];
  snprintf(b, sizeof(b), "No. %-4d", number.value());
  lv_label_set_text(kpadLbl, b);
  lv_obj_clear_flag(kpad, LV_OBJ_FLAG_HIDDEN);
}

void go(Screen s) {
  screen = s;
  lv_obj_t* target = s == Screen::INDEX ? scrIndex : s == Screen::ENTRY ? scrEntry : s == Screen::SEARCH ? scrSearch
                   : s == Screen::MENU ? scrMenu : scrNoData;
  lv_screen_load(target);
  if (s == Screen::INDEX) drawIndex();
  if (s == Screen::ENTRY) drawEntry();
  if (s == Screen::SEARCH) drawSearch();
  if (s == Screen::MENU) drawMenu();
}

void openRecord(int idx) {
  if (idx < 0) return;
  entryIdx = idx;
  tab = T_INFO;
  for (size_t v = 0; v < view.size(); ++v)
    if (view[v] == idx) cursor = (int)v;
  go(Screen::ENTRY);
}

void commitNumber() {
  int id = number.commit(dex::maxId());
  lv_obj_add_flag(kpad, LV_OBJ_FLAG_HIDDEN);
  if (!id) return;
  int idx = dex::indexOfId(id);
  if (idx < 0) { audio::beep(220, 120); return; }
  openRecord(idx);
}

void speak() {
  const dex::Record* r = dex::byIndex(entryIdx);
  if (!r) return;
  if (audio::busy()) { audio::stop(); isSpeaking = false; leds::setMode(leds::IDLE); return; }
  bool ok = audio::playVoice(dex::voicePath(r->id).c_str());
  if (!ok) ok = audio::playCry(dex::cryPath(r->id).c_str());
  if (ok) { isSpeaking = true; leds::setMode(leds::SPEAKING); }
}
}  // namespace

namespace ui {

Settings& settings() { return cfg; }
bool speaking() { return isSpeaking; }

void begin() {
  loadSettings();
  scrNoData = newScreen();
  label(scrNoData, &lv_font_montserrat_20, CYAN, 12, 20, "NO CONTENT IMAGE");
  lv_obj_t* l = label(scrNoData, &lv_font_montserrat_14, TEXT, 12, 60,
                      "Run tools/build_flash.py on your PC,\nthen upload the LittleFS image over USB-C:\n\n"
                      "  pio run -t uploadfs\n\nKeys, LEDs, audio and the lid\nswitch still work (test mode).");
  lv_obj_set_width(l, 296);
  buildIndex();
  buildEntry();
  buildSearch();
  buildMenu();
  kpad = panel(lv_layer_top(), 70, 80, 180, 70, GREEN);
  label(kpad, &lv_font_montserrat_12, CYAN, 4, 0, "JUMP TO");
  kpadLbl = label(kpad, &lv_font_montserrat_28, GREEN, 8, 20);
  lv_obj_add_flag(kpad, LV_OBJ_FLAG_HIDDEN);
  lowBatt = panel(lv_layer_top(), 40, 90, 240, 60, RED);
  label(lowBatt, &lv_font_montserrat_20, RED, 10, 12, "REPLACE BATTERIES");
  lv_obj_add_flag(lowBatt, LV_OBJ_FLAG_HIDDEN);
  saveSettings();
  if (dex::available()) { rebuildView(); go(Screen::INDEX); } else go(Screen::NODATA);
}

void showLowBattery(float) { lv_obj_clear_flag(lowBatt, LV_OBJ_FLAG_HIDDEN); leds::setMode(leds::LOWBATT); }

void onKey(Key k) {
  if (screen == Screen::NODATA) { audio::beep(440 + 40 * k, 60); return; }   // hardware test mode
  int digit = keyDigit(k);
  // digits jump anywhere except while typing a T9 search
  if (digit >= 0 && screen != Screen::SEARCH) {
    if (number.push(digit, millis())) commitNumber(); else showKeypad();
    return;
  }
  if (number.active()) {
    if (k == K_OK || k == K_A) { commitNumber(); return; }
    if (k == K_BACK) { number.clear(); lv_obj_add_flag(kpad, LV_OBJ_FLAG_HIDDEN); return; }
  }
  if (k == K_MENU && screen != Screen::MENU) { go(Screen::MENU); return; }
  switch (screen) {
    case Screen::INDEX: {
      int n = (int)view.size();
      if (!n) { if (k == K_MENU) go(Screen::MENU); return; }
      if (k == K_RIGHT) cursor = min(n - 1, cursor + 1);
      else if (k == K_LEFT) cursor = max(0, cursor - 1);
      else if (k == K_DOWN) cursor = min(n - 1, cursor + 2);
      else if (k == K_UP) cursor = max(0, cursor - 2);
      else if (k == K_A || k == K_OK) { openRecord(view[cursor]); return; }
      else if (k == K_SEARCH) { t9 = ""; t9sel = 0; go(Screen::SEARCH); return; }
      else if (k == K_REG) dex::setRegistered(dex::byIndex(view[cursor])->id, !dex::isRegistered(dex::byIndex(view[cursor])->id));
      drawIndex();
      break;
    }
    case Screen::ENTRY: {
      const dex::Record* r = dex::byIndex(entryIdx);
      if (k == K_BACK) { audio::stop(); go(Screen::INDEX); }
      else if (k == K_MODE) { tab = (Tab)((tab + 1) % T_COUNT); drawTab(); }
      else if (k == K_RIGHT && !view.empty()) { cursor = min((int)view.size() - 1, cursor + 1); entryIdx = view[cursor]; drawEntry(); }
      else if (k == K_LEFT && !view.empty()) { cursor = max(0, cursor - 1); entryIdx = view[cursor]; drawEntry(); }
      else if (k == K_DOWN) lv_obj_scroll_by(eBody, 0, -40, LV_ANIM_ON);
      else if (k == K_UP) lv_obj_scroll_by(eBody, 0, 40, LV_ANIM_ON);
      else if (k == K_VOICE) speak();
      else if (k == K_A || k == K_OK) audio::playCry(dex::cryPath(r->id).c_str());
      else if (k == K_REG && r) { dex::setRegistered(r->id, !dex::isRegistered(r->id)); drawEntry(); audio::beep(1320, 50); }
      else if (k == K_SEARCH) { t9 = ""; t9sel = 0; go(Screen::SEARCH); }
      break;
    }
    case Screen::SEARCH: {
      if (digit >= 2) { t9 += (char)('0' + digit); t9sel = 0; }
      else if (k == K_BACK) { if (t9.length()) t9.remove(t9.length() - 1); else { go(Screen::INDEX); return; } }
      else if (k == K_DOWN) t9sel = min((int)t9hits.size() - 1, t9sel + 1);
      else if (k == K_UP) t9sel = max(0, t9sel - 1);
      else if ((k == K_OK || k == K_A) && !t9hits.empty()) { openRecord(t9hits[t9sel]); return; }
      drawSearch();
      break;
    }
    case Screen::MENU: {
      if (k == K_DOWN) menuSel = (menuSel + 1) % kMenuN;
      else if (k == K_UP) menuSel = (menuSel + kMenuN - 1) % kMenuN;
      else if (k == K_RIGHT) { menuAdjust(+1); return; }
      else if (k == K_LEFT) { menuAdjust(-1); return; }
      else if (k == K_OK || k == K_A) {
        if (menuSel == 2 && dex::count()) { openRecord(random(dex::count())); return; }
        menuAdjust(+1);
        return;
      } else if (k == K_BACK || k == K_MENU) { go(entryIdx >= 0 ? Screen::ENTRY : Screen::INDEX); return; }
      drawMenu();
      break;
    }
    default: break;
  }
}

void tick(uint32_t now) {
  if (number.timedOut(now)) commitNumber();
  if (isSpeaking && !audio::busy()) { isSpeaking = false; leds::setMode(leds::IDLE); }
  static uint32_t lastWave = 0, lastBatt = 0;
  if (screen == Screen::ENTRY && now - lastWave > 40) {
    lastWave = now;
    uint8_t e = audio::envelope();
    for (int i = 0; i < 16; ++i) {
      int h = 2 + (e * (8 + ((i * 7 + now / 40) % 9))) / 255 * 3;   // pseudo-spectrum look
      lv_obj_set_height(eWave[i], h);
      lv_obj_set_y(eWave[i], 190 - h);
    }
  }
  if (now - lastBatt > 2000 && battLbl) {
    lastBatt = now;
    display::refreshBacklight();   // battery-compensated backlight duty
    pc::BattState st = power::state();
    lv_label_set_text_fmt(battLbl, "%s %d%%", st == pc::BattState::USB ? LV_SYMBOL_USB : LV_SYMBOL_BATTERY_FULL,
                          power::percent());
  }
}

}  // namespace ui
