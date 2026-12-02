# Handheld Kanto-Style Pokédex — Project Specification (Stage 1)

| | |
|---|---|
| **Revision** | **C.4** (implemented; see the C.2, C.3 and C.4 tables) |
| **Date** | 2026-11-30 |
| **Scope** | System architecture, power, pin-out, mechanical envelope, UI and state machine |
| **Companion docs** | [`BOM.md`](BOM.md) rev C, which includes JLCPCB PCB + PCBA + tariff + shipping in the $100 |

> **Status legend.** ✅ = fixed decision · 🔶 = preliminary, confirm at the next stage · ❓ = open question for you.

### Rev C.4 changes (display from LCSC, 2026-12-01)

| Area | Rev C.3 | Rev C.4 | Why |
|---|---|---|---|
| Display | Tailor Pixels TTH028BVS-01, 2.8″, 16-pin 0.5 mm, tail left | **HS HS24CG003-ARX (LCSC C5329583)**, 2.4″ IPS ST7789T3, 69 × 50 → **60.26 × 42.72 × ≈ 3.9 mm**, 16-pin **1.0 mm** FPC, 17.9 mm tail leaving the **right** edge and folding under the panel; firmware rotation 1 | Buy from a known distributor (LCSC, ships with the JLC order); fixed price $4.06, 214 in stock |
| J2 | ZX-0.5FPC-2H-HFJ16P (shared with J3) | **HDGC 1.0-B-16PWB (C2915496)**, 1.0 mm dual-contact right-angle, at (64, 69) rotated 90°, opening toward the panel edge; connector pin k = panel pin 17 − k | Panel pitch; +1 Extended part |
| Backlight | R12 = 22 Ω | **R12 + R29 = 2 × 22 Ω** (Basic C17958) in series | Panel I<sub>F</sub> abs. max 80 mA total: peak ≤ 80 mA on fresh cells; 33/39/47 Ω 1206 are Extended |
| Touch pins 3–6 | — | Grounded with the panel GND pins | Resistive touch layer unused |
| Main body | 27 mm deep, TFT 2.4 | **28.5 mm** deep, TFT 3.9 (assumed with touch layer — verify on the part) | Panel thickness |
| Screen window | 59 × 44.5 | 50.2 × 38.0 (active area 48.96 × 36.72 assumed centred) | Smaller panel |

### Rev C.3 changes (mainboard routing, 2026-11-30)

| Area | Rev C.2 | Rev C.3 | Why |
|---|---|---|---|
| GPIO allocation | Grouped by function | Re-assigned by `hardware/tools/pin_assign.py` (§3) | The old map sent display, key and LED nets out of the wrong module edges; the board could not be routed on 2 layers |
| BOOT switch SW10 | (8, 60), on GPIO0 = TFT_CS | (39.5, 57.5), on GPIO0 = COL4 | Next to GPIO0. Internal; pressing it reads as the COL4 keys |
| Debug pads J5 | (88.5, 50): GND, 3V3, TX, RX, IO46, TE | (52, 95): GND, 3V3, TX, RX, GPIO0, GPIO15 | Next to UART0; GPIO0 allows manual download mode |
| VBAT divider R9/R10/C9 | Right of the module, y 71–78 | Right of the module, y 86–90 | Next to its new GPIO (IO2) and clear of the display-signal escape |
| Panel NC pins 3/5/14 | Tied together | One stub net each (3 ERC "dangling" warnings, intended) | The tie had to run round the whole FPC pin row |

### Rev C.2 changes (Stage 2–5 implementation, 2026-11-30)

Rev C.1 text below is kept for history; where they differ, **this table wins**. Gate decisions are logged in `GATES.md`.

| Area | Rev C.1 | Rev C.2 | Why |
|---|---|---|---|
| Buck | TLV62569 | **TPS629210DRLR** (C5219301), FB 1 M / 220 k → 3.33 V, MODE = GND | TLV62569 VIN max 5.5 V < 6.4 V fresh 4 × AA |
| Inductor | SWPA4030 (Basic?) | **SMNR4020-2.2UH** (C135262), Extended | JLC has no Basic/Preferred 2.2 µH power inductor |
| Display | 18-pin panel TBD | **Tailor Pixels TTH028BVS-01**, 16-pin 0.5 mm, mounted with its tail on the **left**, rotation 3 | Only 2.8″ ST7789 panel with a documented pin-out |
| ZIFs / hinge FFC | AFC07 18-pin | **ZX-0.5FPC-2H-HFJ16P** 16-pin double-sided contact (C19191130); hinge FFC 16-pin Type A, cover pin k = main pin 17 − k | Contact side can't be wrong; one part number |
| Backlight | 3V3_SW + R | **VIN_SYS → R12 22 Ω 1206 → LEDA**, battery-compensated PWM (≤ 70 mA avg) | Panel Vf 3.2 V @ 20 mA, too little headroom from 3.3 V |
| USB-C | USB-TYPE-C-019 | **TYPE-C-31-M-12** (C165948) | Old part's symbol/footprint pin mismatch |
| TE | spare pad | **GPIO48 = TFT_TE** | Tear-free flushes |
| LEDs | blue/yellow/green 0603 | Basic only: **white** behind the blue dome, red 0603, yellow/green 0805 | No Basic blue LED exists |
| Z-stack | spacer 2.5 mm, body 26 mm | **spacer 3.5 mm, body 27 mm** | ESP32 module (3.1 mm) sits under the TFT |
| Red dots | Y 103 | **Y 104.5** | TFT module ends at Y 103 |
| Magnets | main (3, 30) | main **(15.5, 7), (15.5, 40)**; cover (84.5, 3), (84.5, 36) | (3, 30) is not under the closed cover |

### Rev C changes, and why

The $100 now has to cover JLCPCB fabrication, assembly, the 35 % US tariff and shipping. Price research on 2026-11-30 (sources in `BOM.md`) showed two things:

- JLCPCB's **fixed costs** dominate: $8.18 setup + $1.53 stencil per assembled design, and **$3.07 per unique Extended part**, against a **35 % duty** on goods.
- The parts themselves are a minor share.

Rev C is therefore designed around **as few Extended parts as possible**.

| Change | Removes | Saves (incl. 35 % duty) |
|---|---|---|
| **Wi-Fi/BLE removed**: radio never initialised; firmware updates over USB-C | Network features | — |
| ESP32-S3-WROOM-1-**N16** (no PSRAM) instead of N16R8 | PSRAM | ≈ $2.70 |
| Single **TLV62569 buck** (100 % duty capable) instead of 2 × TPS63060 buck-boost | 2 converters, 2 inductors | ≈ $3 |
| **microSD removed**: all content in the 16 MB flash, with voice readouts compressed by **Codec2** | Socket, card, 3 GPIOs | ≈ $10 |
| **Keys scanned directly by the ESP32** (5 × 5 matrix) | TCA8418 (Extended) | ≈ $5 |
| **Lid switch** = the same tactile switch as the keys, pressed by the cover | DRV5032 (Extended) + 1 magnet | ≈ $5 |
| **Speaker driven by a 4-MOSFET H-bridge** (Basic parts, ESP32 MCPWM) | MAX98357A (Extended) | ≈ $7.50 |
| **Hinge cable = 18-pin FFC**, using the **same ZIF connector** as the display | JST-SH (Extended), crimped leads | ≈ $5 |
| Both PCBs ≤ 100 × 100 mm, ordered as two designs in one cart (no panel) | Panel and multi-design fees | ≈ $8–15 |
| **C.1:** the battery-holder and speaker leads go into **plated through-holes that you hand-solder** (4 easy THT joints) | JST-PH SMD (Extended); global-sourced Keystone holder | ≈ $4.55 (+ $5–25 vs. Keystone) |
| All McMaster items replaced with AliExpress equivalents | McMaster minimum order and shipping | ≈ $20 |

---

## 0. Key decisions at a glance

| Topic | Decision |
|---|---|
| MCU | ✅ ESP32-S3-WROOM-1-**N16** (16 MB quad flash, no PSRAM, radio unused) |
| Storage | ✅ All content in on-chip flash. Firmware ≈ 1.5 MB; LittleFS ≈ 14 MB, of which ≈ 9 MB is used (§7.2) |
| Power | ✅ 4 × AA → reverse-polarity P-FET → **TLV62569** sync buck at 3.3 V. It runs at 100 % duty, so it regulates down to the 3.6 V cut-off. Wakes are driven by the lid |
| Power switch | ✅ None. Closing the lid puts the device in deep sleep (≈ 50 µA) |
| Display | ✅ 2.4″ IPS 320 × 240 (4:3), ST7789T3, SPI, bare panel HS24CG003-ARX with a 16-pin 1.0 mm FPC into a dual-contact connector (rev C.4) |
| Inputs | ✅ 22 keys in a direct 5 × 5 GPIO matrix. Wake from sleep through ext1 on the column pins |
| Audio | ✅ Full H-bridge (2 × AO3400A + 2 × AO3401A) driven by ESP32 MCPWM with dead-time; 8 Ω speaker; ≈ 0.5 W peak |
| Voice | ✅ Pre-rendered on your PC (Piper TTS, free), encoded with Codec2 at 2400 bit/s (≈ 3 KB per readout). It sounds pleasantly "radio-robotic" |
| LEDs | ✅ 10 discrete 0603 LEDs, all JLC Basic parts |
| USB-C | ✅ Data only. VBUS feeds in through a Schottky diode, and a P-FET blocks back-feed into the cells (no charging) |
| PCBs | ✅ Two 2-layer designs, each **≤ 100 × 100 mm** (promo price). SMD on one side only. **6 Extended parts in total** (§4.1) |
| User assembly | ✅ Plug in 2 flex cables (display, hinge FFC). **Make 4 THT solder joints** (battery leads, speaker leads). Press in the tube and 2 magnets, then snap the shells shut. **No SMD soldering** |

---

## 1. System block diagram

```mermaid
flowchart LR
  AA["4× AA alkaline<br/>3.6 – 6.4 V<br/>(holder leads → THT pads)"] --> Q1["Q1 AO3401A<br/>reverse polarity +<br/>USB back-feed block"]
  USB["USB-C (data)<br/>VBUS→SS14"] --> Q1
  Q1 --> VSYS["VIN_SYS"]
  VSYS --> BUCK["U2 TLV62569<br/>3.3 V, 100 % duty"]
  VSYS --> DIV["1 M / 470 k → GPIO1"]
  BUCK --> ESP["U1 ESP32-S3-WROOM-1-N16<br/>(radio off)"]
  BUCK --> Q2["Q2 AO3401A → 3V3_SW"]
  Q2 --> TFT["2.4″ IPS ST7789<br/>(J2, 1.0 mm FPC)"]
  Q2 --> BL["Backlight<br/>2N7002 PWM"]
  BUCK --> HB["H-bridge<br/>2×AO3400A + 2×AO3401A"] --> SPK["8 Ω speaker<br/>(leads → THT pads)"]
  ESP --> LEDS["10 LEDs: dome ×2, R/Y/G,<br/>red dots ×2, green window ×2"]
  ESP <-->|"5×5 matrix"| KEYS["8 main-body keys<br/>+ lid switch"]
  ESP <-->|"18-pin FFC around the hinge axle<br/>(ZIF #2 ↔ ZIF #3)"| COVER["COVER BOARD (passive)<br/>14 keys + yellow LED"]
```

### 1.1 Power domains

| Domain | Source | In deep sleep | Loads |
|---|---|---|---|
| `VIN_SYS` | Battery through Q1, or USB through D1 | — | Buck, divider |
| `3V3` | TLV62569, always on | **On** | ESP32-S3, LEDs, H-bridge, key matrix |
| `3V3_SW` | Q2 P-FET. Its gate is pulled up, so it is **off whenever the GPIO floats** | Off | TFT logic + backlight |

---

## 2. Power system (alkaline only — no LiPo, no charging)

### 2.1 Schematic intent

```
 BAT+ ─THT─► Q1 AO3401A (D→S) ─┬─► VIN_SYS ─ 2×22 µF ─► U2 TLV62569 (EN=VIN) ─ L 2.2 µH ─► 3V3 (2×22 µF)
            G                 │
   VBUS ─10k┤                 └─ 1 MΩ / 470 kΩ ─► GPIO1 (100 nF)
           100k─GND
 VBUS ─► D1 SS14/B5819W ─► VIN_SYS
 3V3 ─► Q2 AO3401A ─► 3V3_SW   (gate 100 k pull-up; GPIO18 low = ON)
```

**Reverse polarity and USB isolation:** same as rev B.
- Q1's body diode conducts first and turns the channel on, so a cell inserted backwards blocks it.
- Q1's gate is tied to VBUS, so a USB connection can never push current into the alkalines.

### 2.2 Why a plain buck is enough

The TLV62569 enters 100 % duty when $V_{IN}$ approaches $V_{OUT}$. In that mode

$$V_{OUT}\approx V_{IN}-I_{LOAD}\,(R_{DS,HS}+R_{DCR})\approx3.6\ \text{V}-0.4\ \text{A}\times0.15\ \Omega\approx3.54\ \text{V}$$

so the rail stays regulated at 3.3 V down to the 3.6 V low-battery cut-off (0.9 V per cell), even during audio peaks. A buck-boost would only matter below that point, where alkalines have almost no energy left. Iq is 35 µA typ ([TI datasheet](https://www.ti.com/lit/pdf/slvsdg1)).

### 2.3 Battery monitor

$$V_{ADC}=V_{BAT}\cdot\frac{470\ \text{k}\Omega}{1.47\ \text{M}\Omega}\approx0.32\,V_{BAT}$$

The divider draws about 4.4 µA. Battery percentage uses the rev B alkaline table. Firmware warns at 4.4 V and shuts down at 3.6 V.

### 2.4 Power budget

$P_{in}=\frac{P_{3V3}}{\eta}$ with $\eta\approx0.90$. The ESP32 runs at 160 MHz with the RF block never powered.

| Load | Browse (mA) | Voice / cry (mA) |
|---|---|---|
| ESP32-S3; 240 MHz while decoding Codec2 | 40 | 60 |
| TFT logic | 5 | 5 |
| Backlight at 3.3 V, 50 % PWM | 30 | 30 |
| LEDs (dome breathing; voice-synced during audio) | 10 | 20 |
| H-bridge + speaker (≈ 0.25 W average audio) | 0 | 90 |
| **3V3 total** | **85 mA → 0.28 W** | **205 mA → 0.68 W** |
| **Battery input** | **≈ 0.31 W (≈ 65 mA)** | **≈ 0.76 W (≈ 160 mA)** |

Usable pack energy:

$$E\approx4\times1.2\ \text{V}\times2.0\ \text{Ah}=9.6\ \text{Wh}$$

| Profile | $\bar P$ | Runtime $t=\frac{E}{\bar P}$ |
|---|---|---|
| Browse only | 0.31 W | ≈ 30 h |
| **Mixed: 80 % browse, 20 % audio** | $0.8(0.31)+0.2(0.76)=0.40$ W | **≈ 24 h** |

**Deep sleep:**

| Item | Current |
|---|---|
| TLV62569 Iq | ≈ 35 µA |
| ESP32-S3 ext1, reflected to the battery | ≈ 7 µA |
| Divider | 4.4 µA |
| Lid-switch pull-up (1 MΩ, only while closed) | 3.3 µA |
| **Total** | **≈ 50 µA** (≈ 22 % of the cells per year) |

---

## 3. ESP32-S3-WROOM-1-N16 GPIO allocation

GPIO26–32 are reserved for flash. The N16 has no PSRAM, so **GPIO35–37 are free**. That gives 34 usable pins (excluding USB on 19/20): **31 used, 1 spare** (+ UART0).

**Rev C.3:** the allocation was re-done by `hardware/tools/pin_assign.py` (crossing-minimising assignment) so that each net leaves the module on the side that faces its destination: display signals on the right edge in the same order as the FPC, status LEDs on the upper-left edge, audio and key rows on the bottom edge. Rules kept: columns and LID on RTC GPIOs (ext1 wake), VBAT on ADC1, straps only on nets that read correctly at reset. Rows only need digital pad hold in sleep, so they can sit on any GPIO.

| GPIO | Net | Notes |
|---|---|---|
| 0 | `COL4` | Strap: 10 k pull-up (R8). BOOT switch (SW10, inside the shell) to GND for recovery; it reads as COL4 keys while pressed |
| 18 / 3 / 10 / 17 / 0 | `COL0 / COL1 / COL2 / COL3 / COL4` | Inputs with internal pull-ups. All RTC-capable, so they serve as **ext1 ANY_LOW** wake when the lid is open |
| 8 | `LID` | Tactile switch to GND, 1 MΩ pull-up. Low = closed. **ext1 ANY_HIGH** wake when the lid is closed |
| 48 / 47 / 13 / 12 / 16 | `ROW0 / ROW1 / ROW2 / ROW3 / ROW4` | Open-drain scan outputs, held low during sleep (digital pad hold) so any key pulls a column low |
| 2 | `VBAT_SENSE` | ADC1_CH1 |
| 40 / 38 / 39 / 42 / 41 / 37 | `TFT_SCK / MOSI / DC / RST / CS / TE` | SPI2 through the GPIO matrix at 40 MHz |
| 36 | `PWM_BL` | AO3400A → backlight |
| 35 | `EN_3V3_SW_N` | Q2 gate. Floating = off |
| 4 | `PWM_DOME` | 2N7002 → 2 white LEDs behind the blue dome |
| 11 / 9 / 21 / 14 | `AUD_AH / AUD_AL / AUD_BH / AUD_BL` | MCPWM complementary pairs with 300 ns dead time, ≈ 48 kHz, 3-level modulation (zero current at idle). P-gate 100 k pull-up and N-gate 100 k pull-down keep the bridge OFF at reset |
| 6 / 7 / 1 | `LED_R / LED_Y / LED_G` | Status lights, direct drive ≈ 4 mA |
| 5 | `LED_DOTS` | 2 red dots above the screen |
| 46 | `LED_WINDOW` | Green status window. Strap: the LED + resistor to GND keeps it low at boot ✓ |
| 45 | `LED_COVER` | Cover yellow light, through the FFC. Strap (VDD_SPI): LED + resistor to GND keeps it low at boot ✓ |
| 43 / 44 | `UART_TX / UART_RX` | UART0 debug pads (J5, with GND, 3V3, GPIO0) |
| 15 | spare | Test pad J5.6 |
| 19 / 20 | `USB_D− / D+` | Native USB-Serial/JTAG |

### 3.1 Key matrix (diode-free; firmware masks the ghosting that 3-key combinations can cause)

| | C0 | C1 | C2 | C3 | C4 | Location |
|---|---|---|---|---|---|---|
| **R0** | 1 | 2 | 3 | 4 | 5 | Cover |
| **R1** | 6 | 7 | 8 | 9 | 0 | Cover |
| **R2** | WHITE_L (Back) | WHITE_R (OK) | DARK_1 (Mode) | DARK_2 (Search) | — | Cover |
| **R3** | UP | DOWN | LEFT | RIGHT | — | Main |
| **R4** | A (round) | VOICE (red pill) | REG (blue pill) | MENU (small red) | — | Main |

### 3.2 Hinge FFC (18-pin, 0.5 mm, Type A, ≈ 120 mm)

| Pins | 1, 2 | 3–5 | 6–10 | 11 | 12 | 13–18 |
|---|---|---|---|---|---|---|
| Signal | GND | ROW0–ROW2 | COL0–COL4 | `LED_COVER` | GND | Spare. Reserved for a future cover display: 3V3, SDA, SCL |

---

## 4. Boards (input to Stage 2)

| Board | Size | SMD side (JLC Economic) | Off-board plugs |
|---|---|---|---|
| **Mainboard** | **≤ 94 × 100 mm**, 2-layer | ESP32, buck, H-bridge, USB-C, display FPC connector (1.0 mm) + hinge ZIF (0.5 mm), 10 tactile switches (8 keys + lid + BOOT), 9 LEDs | Display flex, FFC; **4 THT pads** for the battery and speaker leads (2.0 mm-pitch holes with strain-relief slots) |
| **Cover board** | **≤ 82 × 96 mm**, 2-layer | 14 tactile switches, 1 ZIF, 1 yellow LED, 1 resistor | FFC |

The mainboard now spans Y 10–110 only. The dome and R/Y/G lights in the top band (Y 112–136) are fed by **printed translucent light guides** from LEDs at the board's top edge. The radio is unused, so the antenna keep-out is no longer critical.

### 4.1 Extended-part count: 5 loading fees ($3.07 each)

| Board | Extended parts |
|---|---|
| Mainboard (4) | ESP32-S3-WROOM-1-N16, TLV62569DBVR, USB-C receptacle, FPC 18-pin 0.5 mm ZIF (one fee covers both ZIFs) |
| Cover (1) | FPC 18-pin ZIF. It is a separate order, so the fee is charged again |

🔶 **Not yet confirmed as Basic: the 2.2 µH inductor and the SS14/B5819W diode.** Stage 2 will pick Basic parts, and the BOM carries one contingency fee.

---

## 5. Mechanical envelope 🔶 (anime-traced)

**Coordinates:** origin at the main body's front-face bottom-left; X right, Y up, Z toward the user; mm.

| Part | W × H × D | Notes |
|---|---|---|
| Main body | 100 × 136 × 28.5 | Top band (Y 112–136) holds the dome and lights. Diagonal shoulder down to the hinge |
| Hinge spine | Ø12 barrel at X = 106, Y 4–108 | Hollow printed barrel with a **6 mm stainless tube axle** |
| Cover | 88 × 104 × **7.5** | Thin, passive. Its hinge-side top corner has a 16 mm × 45° chamfer |
| Closed | 112 × 136 × ≈ 36 | |

**Z-stacks:**

| Part | Layers (thickness in mm) | Total |
|---|---|---|
| Main body | front plate 1.6 · TFT 3.9 · spacer 3.5 · mainboard 1.6 · AA holder ≈ 16 · rear shell / door 1.6 | 28.5 (rev C.4) |
| Cover | inner plate 1.5 · caps 0.8 · switch 1.5 · board 1.6 · gap 0.4 · outer shell 1.6 | 7.5 |

The **AA holder** is a 1 × 4 side-by-side holder with wire leads, which you solder into 2 THT pads. It sits in a printed bay below the mainboard's lower half. The door is a snap fit.

**Hinge cable:** the FFC leaves the mainboard ZIF and enters the hollow barrel through a slot. Inside, it wraps about 1.25 turns around the stainless axle as a clock-spring (bend radius ≥ 4 mm), then exits through a second slot into the cover. Opening the cover through 180° only loosens or tightens the coil. Laptop and flip-phone hinges use the same method.

**Front-face layout:** unchanged from rev B (dome, R/Y/G, light-grey bezel with red dots and grille, MENU, round A, red/blue pills, green window, D-pad), with two additions:

| Feature | Position | Notes |
|---|---|---|
| **Lid plunger** | Main (94, 100), next to the spine | A Ø3 printed plunger, pressed by a nub on the cover's inner face when closed |
| **Latch** | 2 × 6 × 2 mm N52 magnets: main (3, 30) and the cover's free edge | Pressed in |

The USB-C slot stays on the left wall. There is no microSD slot.

### 5.1 What you assemble (no soldering)

1. Fold the display tail under the panel and push it fully into J2 (non-latching). Rest the TFT on its spacer frame.
2. Insert the FFC into ZIF #2 (mainboard). Route it around the axle inside the barrel, then into ZIF #3 (cover board).
3. Press the tube axle and the 2 magnets into place.
4. **Solder 4 THT joints**: battery holder red/black and speaker leads into the labelled through-holes. Tuck the leads into the strain-relief slots.
5. Snap both shells closed (printed cantilever clips, no screws). Snap on the battery door.
6. Insert 4 × AA and connect USB-C once to load the firmware + content image (§7.2).

---

## 6. UI design (LVGL 9, 320 × 240)

Unchanged from rev B:
- Main screen: colour **IPS LCD**. Green window: backlit.
- Screens: INDEX (2 × 2), ENTRY tabs INFO / STATS / MOVES / EVO, keypad jump overlay, T9 search, MENU (filters, sort, random, sound, brightness, sleep timeout, battery).
- Control map and the 18 type-colour chips: same.

**Removed:** the Wi-Fi menu items.

### 6.1 State machine

```mermaid
stateDiagram-v2
  [*] --> Boot
  Boot --> Sleep: lid closed
  Boot --> Index: lid open (1 s splash, LED sweep)
  Index --> Entry: A / OK
  Entry --> Index: BACK
  Entry --> Entry: MODE / ◄► / Evo jump
  Index --> Keypad: digit
  Entry --> Keypad: digit
  Keypad --> Entry: OK / 4th digit / 1.5 s
  Index --> Search: DARK_2
  Search --> Entry: OK
  Index --> Menu: MENU
  Entry --> Menu: MENU
  Menu --> Index: apply / BACK
  Entry --> Speaking: VOICE
  Speaking --> Entry: end / VOICE
  state "Any awake state" as Any
  Any --> Sleep: lid closed / 90 s idle
  Any --> LowBattery: V_bat < 3.6 V
  Sleep --> Boot: lid opens (LID↑) or key (COLx↓)
  LowBattery --> Sleep: save state
```

---

## 7. Firmware architecture (input to Stage 5)

### 7.1 Stack

| Layer | Choice |
|---|---|
| Build | PlatformIO, Arduino-ESP32 3.x / ESP-IDF 5.x. Wi-Fi and BT disabled in `sdkconfig` (`CONFIG_ESP_WIFI_ENABLED=n`, `CONFIG_BT_ENABLED=n`). USB-CDC console. Verified with `arduino-cli` |
| Display | LovyanGFX ST7789 → LVGL 9, 2 × 320 × 20 line buffers in internal SRAM |
| Keys | 1 kHz matrix scan in a timer task with 20 ms debounce. Before sleep, rows are held low and columns become ext1 sources |
| Audio | MCPWM 3-level H-bridge driver. The sample ISR runs at 8 kHz (Codec2 voice) or 11.025 kHz (cries). Codec2 (LGPL-2.1) and IMA-ADPCM decoders |
| Sync | The audio RMS envelope drives the dome, R/Y/G and red dots, plus the on-screen waveform |
| Storage | LittleFS for content; NVS for settings and the Registered bitset |

### 7.2 Flash budget (16 MB)

| Content | Encoding | Size |
|---|---|---|
| Firmware (LVGL, fonts, codecs, no Wi-Fi) | — | ≈ 1.5 MB (2 MB partition) |
| Sprites, 1025 | 96 × 96 palette PNG | ≈ 1.5 MB |
| Dex data (types, stats, abilities, evolution, moves, flavour text) | Packed binary | ≈ 0.5 MB |
| Cries | IMA-ADPCM 4-bit, 8 kHz, ≈ 1 s each | ≈ 4.1 MB |
| Voice readouts, ≈ 10 s each | Codec2 2400 bit/s | ≈ 3.1 MB |
| **Total in LittleFS** | | **≈ 9.2 MB of ≈ 13.9 MB** |

`tools/build_flash.py` runs on your PC:

1. Pulls the data from PokeAPI.
2. Renders the voices with Piper (offline, free).
3. Encodes everything.
4. Writes one LittleFS image, flashed over USB-C with `esptool` or the browser-based ESP Web Tools.

**No network or API at runtime, and nothing copyrighted is committed to the repo.**

---

## 8. Web-app parity

Same as rev B, except: **Sign in / votes are not supported (no network).** The Registered list lives on the device.

---

## 9. Open items

1. ✅ **Coupons received.** The plan is in `BOM.md` §5. **Order before 2026-12-27**, when the $10 SMT coupon expires.
2. 🔶 **Display panel.** Stage 2 will lock one listing whose FPC is 18-pin at 0.5 mm, so it shares the ZIF part with the hinge. It will also check the backlight forward voltage (Vf), which must be ≤ 3.1 V at 20 mA for 3.3 V drive. If it is higher, add a Basic TPS61040 constant-current boost.
3. 🔶 **Battery holder:** any 1 × 4 flat AA holder with leads. The THT pads accept 22–26 AWG.
4. 🔶 **Basic-class checks** for the inductor and the Schottky diode (Stage 2, inside JLC's BOM tool).
5. **Stages 2–4 tooling.** The EasyEDA Pro, Onshape and Bambu Lab MCP servers are still not connected.
