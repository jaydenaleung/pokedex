# Handheld Kanto-Style Pokédex — Project Specification (Stage 1)

| | |
|---|---|
| **Revision** | **C** (for review, before PCB layout) |
| **Date** | 2026-11-30 |
| **Scope** | System architecture, power, pin-out, mechanical envelope, UI and state machine |
| **Companion docs** | [`BOM.md`](BOM.md) rev B. Next: `PCB_DIMENSIONS.json` (Stage 2), `firmware/` (Stage 5), `ASSEMBLY_MANUAL.md` (Stage 7) |

> **Status legend.** ✅ = fixed decision · 🔶 = preliminary, confirm at the next stage · ❓ = open question for you.

### Changes from rev A

| Change | Reason |
|---|---|
| Removed the camera, AI-scan feature and API key | No recurring API cost. Removes the OV2640, 2 LDOs and the FPC. The device is fully offline |
| Removed the power switch | The lid acts as the power switch (§2.4). The anime prop has no switch either |
| Cover is now a thin **passive** board, 7.5 mm thick | It holds only switches and LEDs. The single TCA8418 on the mainboard scans all 22 keys. Removed the TCA9555 |
| Screen is now **2.8″ IPS, 320 × 240, 4:3**, bare panel on a ZIF connector | Matches the anime screen's proportions. Thinner, and needs no soldering |
| Addressable LEDs replaced by **discrete LEDs** | Removes the level shifter and LED extended-part fees |
| Battery contacts and wires replaced by a **PCB-mounted 4×AA holder** that JLC solders | Zero battery wiring |
| Speaker is now SMD and assembled by JLC | Zero speaker wiring |
| Heat-set inserts replaced by **thread-forming screws** and snap fits | Fewer assembly steps |
| Green window is a backlit status window | Removes a module and connector; the 0.96″ OLED becomes an option |
| Body proportions re-traced from the two anime reference images | Anime accuracy |
| **Rev C: Wi-Fi/BLE removed entirely.** The radio is never initialised (no Wi-Fi/BT libraries linked), and web sync and OTA are dropped. Updates go over USB-C | Simpler firmware, lower power, no network attack surface |

---

## 0. Key decisions at a glance

| Topic | Decision | Why |
|---|---|---|
| MCU | ✅ ESP32-S3-WROOM-1-N16R8, soldered by JLC | 16 MB flash is enough to hold every sprite and the dex data on its own (§7.2). The 8 MB PSRAM holds sprite caches and audio buffers |
| Content storage | ✅ **Stored on the device**, not synced: microSD for audio, plus sprites and data | Fully offline, instant, zero battery cost for networking, and no dependence on the website staying up |
| Batteries | ✅ 4 × AA alkaline in a Keystone 2477-style PCB-mount holder on the mainboard back | About 14 h of mixed use. Body thickness 26 mm |
| Regulators | ✅ 2 × TPS63060 (the same part, so one loading fee): `3V3_AO` always on, `5V_SW` switched | Input range 2.5–12 V covers the full 6.4 → 3.6 V alkaline curve |
| Power switch | ✅ **None.** Closing the lid sleeps at ≈ 60 µA (§2.4) | Anime-accurate, fewer parts, nothing to forget |
| Main display | ✅ 2.8″ IPS TFT, 320 × 240 (4:3), ST7789, SPI, bare panel → ZIF | Colour **LCD**, not OLED (§6.1). Same 4:3 shape as the anime screen |
| Inputs | ✅ One TCA8418 on the mainboard scans a 5 × 5 matrix: 8 left-body keys + 14 cover keys | One I²C chip and one interrupt pin. The cover board has **no ICs** |
| Lid sensing | ✅ DRV5032FB Hall switch + magnet in the cover | Closing sleeps, opening wakes |
| LEDs | ✅ 11 discrete 0603/1206 LEDs on 7 PWM channels | All JLC basic parts except one reverse-mount LED |
| Audio | ✅ MAX98357A I²S amplifier + SMD micro-speaker | Cries and pre-recorded voice readouts from microSD |
| USB-C | ✅ Data only. VBUS enters through a Schottky diode and can never charge the cells (§2.3) | No-LiPo, no-charging rule |
| PCBs | ✅ 2-layer, 1.6 mm. **All SMD on one side**. Both boards panelized into **one JLC PCBA order** | One setup fee, extended-part fees paid once, about 10 extended parts in total (§4.1) |
| User assembly | ✅ **No soldering.** Insert 1 display flex, thread 1 harness, plug 2 connectors, press in tube and magnets, drive 6 screws | §5.6 |

---

## 1. System block diagram

```mermaid
flowchart LR
  AA["4× AA alkaline<br/>3.6 – 6.4 V<br/>(PCB holder)"] --> RPP["Q1 AO3401A<br/>reverse-polarity +<br/>USB back-feed block"]
  USB["USB-C (data)<br/>VBUS→PTC→B5819W"] --> RPP
  RPP --> VSYS["VIN_SYS<br/>220 µF"]
  VSYS --> U2["U2 TPS63060<br/>3V3_AO (always on)"]
  VSYS --> U3["U3 TPS63060<br/>5V_SW (EN = GPIO16)"]
  VSYS --> DIV["VBAT divider → GPIO1"]
  U2 --> ESP["ESP32-S3-WROOM-1<br/>N16R8"]
  U2 --> KP["TCA8418<br/>5×5 key matrix"]
  U2 --> HALL["DRV5032FB<br/>lid sensor"]
  U2 --> Q2["Q2 AO3401A<br/>3V3_SW (GPIO15)"]
  Q2 --> TFT["2.8″ IPS ST7789<br/>320×240 (ZIF)"]
  Q2 --> SD["microSD"]
  U3 --> AMP["MAX98357A"] --> SPK["SMD speaker"]
  U3 --> BL["TFT backlight<br/>(2N7002 PWM)"]
  U3 --> DOME["Dome LEDs ×2 blue<br/>(2N7002 PWM)"]
  ESP --> IND["R / Y / G, red dots ×2,<br/>green window ×2"]
  ESP <-->|"SPI"| TFT
  ESP <-->|"SDMMC 1-bit"| SD
  ESP -->|"I²S"| AMP
  ESP <-->|"I²C 0x34 + INT"| KP
  HALL --> ESP
  KP <-->|"10-wire harness through hinge tube<br/>(8 matrix lines + LED + GND)"| COVER["COVER BOARD (passive)<br/>14 keys, yellow LED,<br/>exterior dot LED"]
  ESP -->|"LED_COVER"| COVER
```

### 1.1 Power domains

| Domain | Source | On in deep sleep? | Loads |
|---|---|---|---|
| `VIN_SYS` | Battery through Q1, or USB through D1 | — | Converters, VBAT divider |
| `3V3_AO` | U2 TPS63060 (EN tied to `VIN_SYS`) | **Yes** | ESP32-S3, TCA8418, DRV5032, I²C pull-ups, discrete indicator LEDs (only while awake) |
| `3V3_SW` | Q2 P-FET from `3V3_AO`. Gate pulled up, so the rail is **off when the GPIO floats in sleep** | No | TFT logic, microSD |
| `5V_SW` | U3 TPS63060. EN pulled down, so it is **off in sleep** | No | MAX98357A, TFT backlight, dome LEDs |

In deep sleep every ESP32 GPIO goes high-impedance (hi-Z), so both switched rails turn themselves off through their gate/EN resistors. No GPIO hold is needed and no signal can back-power an unpowered chip.

---

## 2. Power system (alkaline only — no LiPo, no charging)

### 2.1 Schematic intent

```
 BAT+ (holder) ──► Q1 AO3401A (D→S) ──┬──► VIN_SYS ── 220 µF ──► U2 (3V3_AO, EN=VIN) / U3 (5V_SW, EN=GPIO16, 100 k pull-down)
                    G                 │
         VBUS ─10 k─┤                 └─ 1 MΩ / 470 kΩ ─► GPIO1 (100 nF)
                   100 k ─ GND
 VBUS ─► F1 PTC 0.5 A ─► D1 B5819W ─► VIN_SYS
 3V3_AO ─► Q2 AO3401A ─► 3V3_SW       (gate: 100 k pull-up, GPIO15 pulls low = ON)
```

### 2.2 Reverse-polarity protection

Same as rev A. With the cells in correctly, Q1's body diode conducts first and turns the channel on: $V_{GS}\approx-V_{BAT}$, about 60 mΩ, about 10 mV drop at 150 mA. With the cells reversed, the FET stays off and the body diode is reverse-biased. The holder is also polarity-marked, but this protects against a forced wrong insertion.

### 2.3 USB isolation

VBUS reaches `VIN_SYS` only through F1 + D1. Q1's gate is tied to VBUS (10 kΩ / 100 kΩ). When USB is present the gate rises, so USB can never push current *into* the cells, while the cells can still discharge through the body diode. The full truth table is the same as rev A.

### 2.4 Power switch: why there isn't one

| State | Battery draw | How you get there |
|---|---|---|
| Awake | ≈ 110–260 mA | Open the lid |
| **Lid closed → deep sleep** | **≈ 60 µA** | Close the lid. The Hall sensor triggers sleep within 1 s |
| Idle → deep sleep (lid open) | ≈ 60 µA | 90 s with no key press. Any key wakes it |
| Storage for months | 0 | Take the batteries out |

At 60 µA, a set of AA cells loses $\frac{0.06\ \text{mA}\times 8760\ \text{h}}{2000\ \text{mAh}}\approx 26\,\%$ of capacity per year in sleep. That is about the same as leaving them in a drawer, so a switch would add parts, assembly, and a non-anime feature for no practical gain.

🔶 **Optional:** the mainboard keeps an unpopulated footprint for an SMD slide switch on U2's EN pin, inside the battery bay, if you ever want a hard "ship mode".

### 2.5 Battery-level monitor

$$V_{ADC}=V_{BAT}\cdot\frac{470\ \text{k}\Omega}{1.47\ \text{M}\Omega}\approx0.32\,V_{BAT}\qquad(2.05\ \text{V at }6.4\ \text{V},\ 1.15\ \text{V at }3.6\ \text{V})$$

The divider draws about 4.4 µA. Battery percentage comes from the same alkaline lookup table as rev A, using per-cell voltage under load:

| V/cell | 1.45 | 1.35 | 1.25 | 1.18 | 1.10 | 1.00 | 0.90 |
|---|---|---|---|---|---|---|---|
| % shown | 100 | 80 | 55 | 35 | 15 | 5 | 0 |

**Thresholds:** below 4.4 V the device warns and caps volume. At 3.6 V it saves state and goes to sleep. It wakes only when the battery voltage has recovered above 4.0 V.

### 2.6 Power budget

The ESP32 runs at 160 MHz; the radio is never powered. $P_{in}=\frac{P_{3V3}+P_{5V}}{\eta}$ with $\eta\approx0.88$. Battery current is quoted at $V_{BAT}=4.8$ V.

| Load (rail) | Browse (mA) | Voice / cry (mA) |
|---|---|---|
| ESP32-S3 + PSRAM (3V3) | 55 | 60 |
| TFT logic (3V3) | 5 | 5 |
| microSD (3V3) | 3 | 15 |
| Indicator LEDs, average (3V3) | 3 | 8 |
| TCA8418, Hall sensor, divider (3V3) | 1 | 1 |
| **3V3 subtotal** | **67 mA → 0.22 W** | **89 mA → 0.29 W** |
| TFT backlight, 4 LEDs × 20 mA at 50 % PWM (5V) | 40 | 40 |
| Dome LEDs, breathing / voice-synced (5V) | 5 | 15 |
| MAX98357A + speaker (5V) | 2 | 100 (≈ 0.4 W average audio) |
| **5V subtotal** | **47 mA → 0.24 W** | **155 mA → 0.78 W** |
| **Battery input $P_{in}$** | **0.52 W (≈ 110 mA)** | **1.22 W (≈ 255 mA)** |

Usable pack energy, for moderate-drain AA to 0.9 V per cell:

$$E\approx4\times1.2\ \text{V}\times2.0\ \text{Ah}=9.6\ \text{Wh}$$

| Profile | $\bar P$ | Runtime $t=\frac{E}{\bar P}$ |
|---|---|---|
| Browse only | 0.52 W | ≈ 18 h |
| Mixed: 80 % browse, 20 % audio | $0.8(0.52)+0.2(1.22)=0.66$ W | **≈ 14.5 h** |
| Continuous audio | 1.22 W | ≈ 8 h |

**Deep sleep.** The loads on 3V3_AO add up to about 15–20 µA: ESP32-S3 in ext1 wake (≈ 8 µA), TCA8418 idle (≈ 3–10 µA 🔶) and DRV5032 (≈ 0.5 µA). U2's own input quiescent current adds ≈ 30 µA and the divider 4.4 µA, giving **≈ 55–60 µA total**.

---

## 3. ESP32-S3 GPIO allocation

**28 pins are used and 3 are spare**: 43 and 44 (UART0 test pads) and 45 (strap, left unconnected). GPIO26–37 are reserved for flash and PSRAM.

| GPIO | Net | Dir | Notes |
|---|---|---|---|
| 0 | `TFT_CS` | O | **Strap**: 10 kΩ pull-up keeps it high at boot. A BOOT pad shorts it to GND for USB recovery |
| 1 | `VBAT_SENSE` | AI | ADC1_CH0 |
| 2 | `KEY_INT` | I | TCA8418 INT (open-drain), 10 kΩ pull-up. **ext1 wake, ANY_LOW** when the lid is open |
| 3 | `LID` | I | DRV5032FB push-pull output: **high = lid open**. **ext1 wake, ANY_HIGH** when the lid is closed |
| 4 | `PWM_DOME` | O | 2N7002 → 2 × blue LED from 5V_SW |
| 5 | `LED_RED` | O | Status red (direct drive, about 4 mA) |
| 6 | `LED_YEL` | O | Status yellow |
| 7 | `LED_GRN` | O | Status green |
| 8 | `LED_DOTS` | O | 2 × red dots above the screen |
| 9 | `LED_COVER` | O | Through the hinge: cover yellow LED + exterior dot. RTC-capable, so the ultra-low-power (ULP) core can blink a heartbeat while asleep (optional) |
| 10 | `TFT_SCK` | O | SPI2 at 80 MHz |
| 11 | `TFT_MOSI` | O | |
| 12 | `TFT_DC` | O | |
| 13 | `TFT_RST` | O | |
| 14 | `PWM_BL` | O | 2N7002 → TFT backlight, LEDC at 20 kHz |
| 15 | `EN_3V3_SW_N` | O | Q2 gate. Floating = off |
| 16 | `EN_5V` | O | U3 EN. Floating = off |
| 17 | `I2S_BCLK` | O | |
| 18 | `I2S_LRCLK` | O | |
| 21 | `I2S_DOUT` | O | |
| 38 | `SD_CMD` | IO | SDMMC 1-bit. Pull-ups on 3V3_SW |
| 39 | `SD_CLK` | O | |
| 40 | `SD_D0` | IO | |
| 41 | `SD_DET` | I | Pull-up on 3V3_SW |
| 42 | `VBUS_DET` | I | 100 k / 200 k divider from VBUS |
| 46 | `LED_WINDOW` | O | 2 × green LEDs behind the green status window. **Strap**, but only matters when GPIO0 is low. Internal pull-down = off at boot |
| 47 | `I2C_SDA` | IO | 4.7 kΩ pull-up to 3V3_AO. TCA8418 only, 400 kHz |
| 48 | `I2C_SCL` | O | |
| 43 / 44 | spare | — | UART0 TX/RX test pads for debug |
| 45 | spare | — | Strap (VDD_SPI), left unconnected |
| 19 / 20 | `USB_D− / D+` | IO | Native USB-Serial/JTAG through USBLC6-2 |

**Wake strategy:** the ext1 wake is configured differently for each kind of sleep. If the lid is closed, wake on `LID` going high. If the device went idle with the lid open, wake on `KEY_INT` going low.

### 3.1 TCA8418 key matrix (mainboard, I²C 0x34)

| | C0 | C1 | C2 | C3 | C4 | Location |
|---|---|---|---|---|---|---|
| **R0** | 1 | 2 | 3 | 4 | 5 | Cover |
| **R1** | 6 | 7 | 8 | 9 | 0 | Cover |
| **R2** | WHITE_L (Back) | WHITE_R (OK) | DARK_1 (Mode) | DARK_2 (Search) | — | Cover |
| **R3** | UP | DOWN | LEFT | RIGHT | — | Main body |
| **R4** | A (round) | VOICE (red pill) | REG (blue pill) | MENU (small red) | — | Main body |

Rows R0–R2 and columns C0–C4 run to the cover (8 lines). Rows R3–R4 stay on the mainboard and share C0–C3 there. The TCA8418 debounces in hardware and queues key events in a 10-deep FIFO.

🔶 One LCSC listing marks the TCA8418 "NRND" ([C138713](https://www.lcsc.com/product-image/C138713.html)). It is in stock, and Stage 2 will confirm the lifecycle before ordering.

### 3.2 Hinge harness: 10 conductors, JST-SH 1.0 mm at **both** ends (no soldering)

| Pin | 1–3 | 4–8 | 9 | 10 |
|---|---|---|---|---|
| Signal | R0, R1, R2 | C0–C4 | `LED_COVER` | GND |

The harness is made of pre-crimped loose SH leads (28–30 AWG silicone). You thread the bare crimped contacts through the 4.57 mm bore, then click them into the housings (§5.4). The bundle is about 2.9 mm in diameter.

### 3.3 LEDs (all discrete)

| Ref | Location | Part | Drive |
|---|---|---|---|
| D_DOME1/2 | Behind the blue scanner dome | 0603 blue (JLC basic) | 5V_SW, 2N7002, PWM |
| D_R / D_Y / D_G | Three status lights beside the dome | 0603 red / yellow / green (basic) | GPIO direct, PWM |
| D_DOT1/2 | Two red dots above the screen | 0603 red (basic) | GPIO direct |
| D_WIN1/2 | Green status window | 0603 green (basic) | GPIO direct |
| D_CY | Cover inner yellow light | 0603 yellow (basic) | `LED_COVER` |
| D_CX | Cover **exterior** dot, visible when closed | 1206 **reverse-mount** yellow (shines through a PCB hole) | `LED_COVER`, in parallel with D_CY |

The dome and status LEDs pulse with the voice envelope (§7.4).

---

## 4. Boards (input to Stage 2)

| Board | Size 🔶 | SMD side (JLC) | Other side |
|---|---|---|---|
| **Mainboard** | ≈ 94 × 130 mm, 2-layer | **Front** (faces the screen): ESP32-S3, converters, amp, TCA8418, SMD speaker, microSD, USB-C, ZIF, JST-SH, 8 SMD tactile switches, LEDs | **Rear**: only the 4×AA THT holder, soldered by JLC (THT / global sourcing) |
| **Cover board** | ≈ 82 × 96 mm, 2-layer | **Inner** (faces the keypad): 14 SMD tactile switches, JST-SH, 2 LEDs, 3 resistors | Nothing |

**Keep-outs:** The ESP32 antenna sits at the top edge in the dome band, with ≥ 15 mm of no copper beyond it. Nothing taller than 2.2 mm goes under the TFT footprint, because the TFT rests on a printed spacer frame. THT battery pins land outside the switch areas.

### 4.1 Keeping JLC PCBA cheap

- **Panelize** both boards into one 2-layer panel (about 180 × 132 mm, joined with V-score/mouse bites). That gives one order, **one setup fee**, and each extended part is paid once.
- **About 10 extended parts:** ESP32-S3 module, TPS63060 (counted once for both), MAX98357A, TCA8418, DRV5032, USB-C, microSD socket, ZIF connector, JST-SH 10P (counted once for both boards), SMD speaker, reverse-mount LED. Everything else (LEDs, R/C, AO3401A, 2N7002, USBLC6, tactile switches) is a basic part or a preferred-extended part, to be checked in Stage 2.
- **One THT part** (the battery holder). If JLC cannot source it, the fallback is 2 solder joints by hand.
- JLC economic PCBA assembles at least **2 boards**, so the second set of parts gives you a spare device or spare boards.

---

## 5. Mechanical envelope 🔶 (anime-traced; `PCB_DIMENSIONS.json` will supersede it)

**Coordinates:** the origin is the bottom-left corner of the main body's front face. +X points right, +Y up, +Z toward the user. Units are mm.

### 5.1 Form (from the two reference images)

| Part | W × H × D | Notes |
|---|---|---|
| **Main body (left)** | **100 × 136 × 26** | Pokédex red. A top band (Y 112–136) carries the dome and lights and stays visible when the device is closed. A diagonal shoulder groove runs from the band down to the hinge |
| **Hinge spine** | Ø12 barrel along X = 106, Y 4–108 | Separate cylindrical spine between the halves, as in the anime |
| **Cover (right)** | **88 × 104 × 7.5** | **Thin**, with no batteries or ICs. The hinge-side top corner has a 16 mm × 45° chamfer that follows the main body's shoulder |
| Closed | 112 × 136 × ≈ 34 | |
| Mass 🔶 | ≈ 230 g with cells | |

### 5.2 Z-stack

**Main body (26 mm):**

| Layer | Thickness (mm) |
|---|---|
| Front plate | 1.6 |
| TFT glass and backlight | 2.4 |
| Printed spacer frame (SMD parts ≤ 2.2 mm underneath) | 2.5 |
| Mainboard | 1.6 |
| AA holder (Keystone 2477 height) | 16.0 |
| Rear shell with snap battery door | 1.6 |
| Clearances | ≈ 0.3 |

**Cover (7.5 mm):**

| Layer | Thickness (mm) |
|---|---|
| Inner plate (keys flush) | 1.5 |
| Key-cap flange | 0.8 |
| SMD tactile switch, 5.1 × 5.1 × 1.5 | 1.5 |
| Cover board | 1.6 |
| Clearance | 0.4 |
| Outer shell | 1.6 |

### 5.3 Main body front face

| Feature | Centre (X, Y) | Size | Finish |
|---|---|---|---|
| Scanner dome | (20, 124) | Ø22 lens, Ø28 ring | Translucent blue/cyan print + optional clear acrylic dome. Silver silk ring |
| Red / yellow / green lights | (42, 130) / (50, 130) / (58, 130) | Ø4 | Translucent light pipes |
| Bezel (white/light grey, rounded) | (48, 76) | 74 × 60 | Light-grey PLA |
| Screen window | (48, 78) | 59 × 44.5 (active 57.6 × 43.2) | Glossy black surround |
| Red dots above the screen | (42, 103) / (54, 103) | Ø2 | Lit |
| Speaker grille (bezel, bottom-right) | (74, 51) | 5 slots, 10 × 6 | Speaker underneath on the PCB |
| Small red MENU button (bezel, bottom-left) | (16, 50) | Ø5 | |
| Black round A button | (16, 26) | Ø16 | Matte black |
| Red pill / blue pill | (38, 36) / (58, 36) | 16 × 4 | |
| Green status window | (48, 19) | 30 × 12 | Translucent green |
| D-pad | (82, 22) | 24 × 24 cross | Matte black |
| USB-C / microSD (left side wall) | Y = 92 / Y = 72 | 9.5 × 3.8 / 13 × 2.5 slots | |
| Battery door (rear) | (50, 36) | 68 × 62 | Snap latch, no screw |
| Latch magnet (body) / Hall IC (on PCB) | (3, 30) / (3, 90) | 1/4″ × 1/8″ | Magnet pressed in; ≥ 30 mm from the Hall IC |

### 5.4 Hinge

The hinge is a **stainless tube, 1/4″ OD × 0.18″ ID**, 104 mm long, running through 4 printed knuckles: K1 (body) and K3 (body) are fixed, K2 and K4 (cover) rotate. The tube is pressed into K1 and glued with a drop of CA glue.

The harness enters the tube's top end through an elbow in K1 and leaves the bottom end through an elbow in K4. The wires **only twist** (180° over about 100 mm), with no sharp bends. The Ø12 printed barrel around the tube gives the chunky anime spine.

### 5.5 Cover inner face (X = 0 at the hinge, cover open)

| Feature | Centre (X, Y) | Size |
|---|---|---|
| Black screen panel (decorative glossy black; 🔶 optional real OLED later) | (46, 86) | 64 × 20 |
| Blue keypad 2 × 5 (1–5 / 6–0) | X = 20, 33, 46, 59, 72; Y = 63, 52 | 11 × 9 keys |
| White square keys | (20, 37) / (33, 37) | 10 × 10 |
| Dark rectangular keys | (24, 15) / (52, 15) | 22 × 7 |
| Yellow light | (74, 15) | Ø5 |
| Exterior dot (outer face) | (74, 23) | Ø3 |
| Latch magnet / Hall sense magnet | Free edge, facing (3, 30) / (3, 90) when closed | 1/4″ × 1/8″ |

### 5.6 What you assemble (no soldering)

1. Slide the TFT flex into the ZIF connector and close the latch. Lay the TFT on its spacer frame.
2. Thread the 10 pre-crimped harness leads through the hinge tube, then click them into the two JST-SH housings.
3. Press the tube into K1 with a drop of CA glue, and press 3 magnets into their pockets.
4. Plug both housings into their boards. Drop the mainboard into the front plate and the cover board into its inner plate.
5. Drive 6 thread-forming screws: 4 for the main body, 2 for the cover.
6. Snap on the battery door. Insert 4 × AA and the microSD card.

---

## 6. UI design (LVGL 9, 320 × 240 landscape)

### 6.1 Displays

The main screen is a colour **IPS LCD** (backlit TFT), **not OLED**. Colour OLEDs at 2.8″ are not a commodity hobby part; small ones (1.5″, 128 × 128) cost about $15–20 and are smaller than the anime screen. IPS gives wide viewing angles, deep colour and good daylight readability at the lowest cost.

The green window is a backlit status light by default. 🔶 Optional upgrade: a 0.96″ monochrome OLED behind it.

### 6.2 Visual language (matches the web app)

| Token | Value | Use |
|---|---|---|
| `lcd_green` | `#C5D6A1` with a dot-matrix overlay | Screen background |
| `lcd_ink` | `#1D2B17` | Text, 2 px borders |
| `lcd_dim` | `#6E7F57` | "No.001" labels |
| `shell_red` | `#D7263D` | Headers |
| `accent_blue` | `#3D6EBF` | Selection |
| `accent_yellow` | `#F3C63F` | ★ Registered |
| Type chips | The 18 standard type colours | Same squares as the web app |
| Fonts | Press Start 2P + VT323 (both OFL), converted with `lv_font_conv` | |

Sprites are 96 px, drawn at 1× in the grid and 2× (192 px) on the entry screen.

### 6.3 Screens (320 × 240)

**INDEX:** 4 tiles per page (2 × 2), 257 pages.
```
┌──────────────────────────────────────┐
│ NATIONAL INDEX        1–4 / 1025     │
│ ┌────────────────┐ ┌────────────────┐│
│ │No.001  [sprite]│ │No.002  [sprite]││
│ │Bulbasaur ★  ■■ │ │Ivysaur      ■■ ││
│ └────────────────┘ └────────────────┘│
│ ┌────────────────┐ ┌────────────────┐│
│ │No.003  ...     │ │No.004  ...     ││
│ └────────────────┘ └────────────────┘│
│ B index · A open · hold A random     │
└──────────────────────────────────────┘
```

**ENTRY** has four tabs. MODE (DARK_1) or D-pad ◄► cycles them.

| Tab | Contents |
|---|---|
| **INFO** | 2× sprite · No. · name · genus · type chips · height and weight · abilities (hidden ability marked) · scrolling flavour text with live voice waveform · ★ Registered |
| **STATS** | 6 animated bars plus base-stat total (BST) |
| **MOVES** | Scrolling list: level / move / type / power / accuracy. Hold REG to cycle Level → TM → Egg |
| **EVO** | Chain of sprite nodes with method labels. A jumps to the selected node |

**KEYPAD OVERLAY:** typing a digit on the cover opens `JUMP TO No. 0 2 5 _` with a live name preview. It jumps on OK, on the 4th digit, or after 1.5 s idle. BACK deletes a digit.

**SEARCH** (DARK_2): T9 multi-tap name search on the cover keypad (2 = ABC …) with a live filtered list.

**MENU** (small red button): Type filter · Gen filter (keypad 1–9) · Sort (No./Name/Height/Weight/BST) · Registered only · Random · Sound / volume · Brightness · Sleep timeout · Battery · About.

### 6.4 Control map

| Control | Short press | Long press |
|---|---|---|
| D-pad | Navigate / page | Repeat |
| Black round **A** | Select / open | **Random** entry |
| Red pill | **VOICE** readout, play/stop | Cry only |
| Blue pill | **REG** toggle Registered | Moves filter |
| Small red button | **MENU** | Mute |
| 0–9 | Jump-to-number / T9 | — |
| White L / White R | **BACK** (B / ⌫) / **OK** | Home / — |
| Dark 1 / Dark 2 | **MODE** (tabs) / **SEARCH** | Previous tab / clear search |
| Lid | Close = sleep, open = wake | — |

### 6.5 State machine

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
  Keypad --> Index: BACK on empty
  Index --> Search: DARK_2
  Search --> Entry: OK on result
  Search --> Index: BACK
  Index --> Menu: MENU
  Entry --> Menu: MENU
  Menu --> Index: apply / BACK
  Entry --> Speaking: VOICE / jump with auto-voice on
  Speaking --> Entry: end / VOICE
  state "Any awake state" as Any
  Any --> Sleep: lid closed / 90 s idle
  Any --> LowBattery: V_bat < 3.6 V
  Sleep --> Boot: lid opens (LID↑) or key (KEY_INT↓)
  LowBattery --> Sleep: save state
```

---

## 7. Firmware architecture (input to Stage 5)

### 7.1 Stack

| Layer | Choice |
|---|---|
| Build | PlatformIO, Arduino-ESP32 3.x (ESP-IDF 5.x), USB-CDC console; verified with `arduino-cli` |
| Display | LovyanGFX ST7789 → LVGL 9, 2 × 320 × 30 partial buffers |
| Audio | I²S, 16 kHz mono WAV from SD. RMS envelope at about 30 Hz drives the LEDs and waveform |
| Input | INT-driven TCA8418 FIFO reader |
| Power | Rail sequencing, ext1 wake by lid state, battery sampling |
| Storage | NVS: settings + Registered bitset (129 bytes) |

### 7.2 On-device storage (answers "sync vs. store locally")

| Content | Size for 1025 entries | Where |
|---|---|---|
| Sprites (96 × 96, palette PNG, decoded at run time) | ≈ 1.5–3 MB | **ESP32 flash** (LittleFS) **or** SD |
| Dex data (types, stats, abilities, evolution, moves, flavour text), compact binary | ≈ 1.5 MB | Flash or SD |
| Cries (16 kHz mono) | ≈ 30–50 MB | **SD** |
| Voice readouts (≈ 8–10 s each) | ≈ 300–350 MB | **SD** |

With 16 MB of flash, all sprites and data fit on the chip itself, so browsing works even with no card. The **audio needs the microSD card**.

Live syncing from the website would need Wi-Fi for every entry. That means about 1–2 s per page, roughly 3× the battery draw, a network connection, and dependence on the site and API staying up. Local storage is simpler, faster and free.

`tools/build_sd.py` runs once on your PC. It pulls the data from PokeAPI, converts the sprites, transcodes the cries, and renders the voice readouts with a **free offline TTS engine (Piper)**. **There is no API cost at any point.** Nothing copyrighted is committed to this repository; the script fetches it for your personal card.

### 7.3 Entry schema

The entry schema is the same JSON as rev A (id, name, genus, gen, types, height, weight, abilities, stats, evolution, moves, flavour text), packed into binary for flash.

### 7.4 LED and voice synchronisation

The audio task computes an RMS value for each 512-sample block and drives:

| LED group | Behaviour |
|---|---|
| Dome | Brightness = 20 % + 80 % × envelope |
| R / Y / G and red dots | "Talking" chase above 3 thresholds |
| Green window | On while awake |
| Cover yellow LED | Lights while the keypad buffer is non-empty; blinks on an invalid number |
| Exterior dot | Optional 5 ms heartbeat every 4 s while asleep (ULP core; < 1 µA average) |

### 7.5 No radio

The Wi-Fi and Bluetooth stacks are excluded from the build (`CONFIG_ESP_WIFI_ENABLED=n`, `CONFIG_BT_ENABLED=n`), and the RF block is never powered.

| Task | How |
|---|---|
| Firmware updates | USB-C: `pio run -t upload`, or the browser-based ESP Web Tools |
| Content updates | Rebuild the microSD card on your PC |
| Registered list | Stays on the device in NVS. 🔶 Optional: export/import it as a file on the SD card |

---

## 8. Web-app parity checklist

| Web app | Device |
|---|---|
| National Index 1–1025, paged | INDEX, 4 per page |
| Search by name / # / type / gen | T9 search, keypad jump, Type/Gen filters |
| TYPE / GEN / SORT | MENU |
| RANDOM | Hold A |
| SOUND ON/OFF | MENU / hold small red button |
| Type chips, "B INDEX · A RANDOM" hint bar | Same |
| Sign in / votes | Not supported (no network). Registered list stays on the device |

---

## 9. Open items

1. 🔶 **Display panel.** Stage 2 will lock one specific 2.8″ IPS ST7789 18-pin FPC panel, with a datasheet, so the ZIF pin-out matches. Candidate: [LCSC C5329584](https://www.lcsc.com/product-detail/C5329584.html), but its listing conflicts on 2.4″ vs 2.8″, so it needs verifying.
2. 🔶 **Battery holder.** Keystone 2477 is on Digi-Key; JLC global sourcing is to be confirmed. Fallback: you solder 2 pins.
3. 🔶 **Cover's black screen.** Decorative by default. A real display would need 3 more harness wires and about $9.
4. **Stages 2–4 tooling.** The EasyEDA Pro, Onshape and Bambu Lab MCP servers are not connected in this session.
