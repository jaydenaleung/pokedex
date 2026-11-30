# Handheld Kanto-Style Pokédex — Project Specification (Stage 1)

| | |
|---|---|
| **Revision** | A (for review, before PCB layout) |
| **Date** | 2026-11-29 |
| **Scope** | System architecture, power, pin-out, mechanical envelope, UI and state machine |
| **Companion docs** | [`BOM.md`](BOM.md) (Stage 6). Next: `PCB_DIMENSIONS.json` (Stage 2), `firmware/` (Stage 5), `ASSEMBLY_MANUAL.md` (Stage 7) |

> **Status legend.** ✅ = fixed decision · 🔶 = preliminary, confirm at the next stage · ❓ = open question for you.

---

## 0. Key decisions at a glance

| Topic | Decision | Why |
|---|---|---|
| MCU | ✅ **ESP32-S3-WROOM-1-N16R8** (16 MB flash, 8 MB octal PSRAM) soldered on the mainboard by JLCPCB | Cheaper and thinner than a dev board, and leaves room in the enclosure. PSRAM holds LVGL frame buffers and camera frames |
| Batteries | ✅ **4 × AA alkaline**, one flat row in a rear bay | AA stores about 2.3× the energy of AAA (≈ 9.6 Wh vs ≈ 4 Wh usable at our drain). AAA would only save ≈ 4 mm of thickness |
| Regulators | ✅ **Two TPS63060 buck-boost converters** (input 2.5–12 V): an always-on 3.3 V rail and a 5 V rail that firmware switches off | Each holds its output across the full 6.4 V → 3.6 V alkaline curve. The common TPS63020 is **not** usable here because its input maximum is 5.5 V |
| Display | ✅ 3.5″ IPS 480×320 SPI module, **ST7796S/U** driver | SPI uses 5 GPIOs. An 8080-parallel bus would not fit next to the camera |
| Secondary display | ✅ 0.91″ 128×32 SSD1306 I²C OLED behind a green-tinted window | Gives the "green mini-screen" a real backlit status line |
| Camera | ✅ OV2640 (24-pin, 0.5 mm FPC), rear-facing. 🔶 OV5640 as a drop-in option (different core-voltage LDO) | Cheapest well-supported sensor, and its JPEG output is good enough for AI identification |
| Inputs | ✅ **TCA9555** on the mainboard (8 left buttons + 8 I/O lines) and **TCA8418** keypad scanner on the cover (14 keys) | All 22 keys and the lid sensor need only **one** ESP32 interrupt pin. The hinge carries only 8 wires |
| LEDs | ✅ 12 addressable RGB LEDs in one daisy chain (SK6812MINI-E reverse-mount + WS2812B-2020) | Dome, R/Y/G, red dots, cover yellow LED and exterior strip all run from one GPIO |
| Lid sensing | ✅ DRV5032FB Hall switch (≈ 0.5 µA) and a magnet in the cover | Closing the lid puts the device to sleep and opening it wakes it, so there is no "on" button to forget |
| USB-C | ✅ Data only (native USB-Serial/JTAG). VBUS enters through a Schottky diode and **can never charge the cells** (§2.3) | Meets the no-LiPo, no-charging rule |
| Voice | ✅ **Pre-rendered** voice readouts stored on microSD and played through I²S → MAX98357A | Works offline and costs no battery for on-device TTS. A scan result simply plays the readout for the identified entry |
| AI scan | ✅ HTTPS → Claude Messages API (vision), model `claude-opus-5-5`, structured JSON output | One request per scan, ≈ $0.01–0.02 each (§7.4) |
| PCB assembly | ✅ SMD parts on **one side only** per board (JLC economic PCBA). All user-facing tactile switches are 6×6 mm through-hole on the other side, hand-soldered or JLC THT | Keeps assembly cheap and keeps switch heights tunable |

**Design-language note:** the shell copies the *look* of the anime clamshell (red body, lens dome, R/Y/G lights, hinged cover). It carries no official logos or wordmarks. Sprites, cries and flavour text are not shipped in this repo. Your own PC downloads them from PokeAPI onto your microSD card for personal use (§7.2).

---

## 1. System block diagram

```mermaid
flowchart LR
  subgraph BAT["Rear battery bay"]
    AA["4× AA alkaline<br/>3.6 – 6.4 V"]
  end
  subgraph MAIN["MAINBOARD (left body)"]
    RPP["Q1 AO3401A<br/>reverse-polarity +<br/>USB back-feed block"]
    USB["USB-C (data)<br/>VBUS→PTC→B5819W"]
    SW1["SW1 slide<br/>(EN lines)"]
    BB3["U2 TPS63060<br/>3V3_AO (always on)"]
    BB5["U3 TPS63060<br/>5V_SW (switched)"]
    LS["Q2 AO3401A<br/>3V3_SW load switch"]
    ESP["U1 ESP32-S3-WROOM-1<br/>N16R8"]
    EXP["U5 TCA9555<br/>8 btns + I/O"]
    HALL["U6 DRV5032FB<br/>lid sensor"]
    AMP["U4 MAX98357A<br/>I²S Class-D"]
    LVL["U7 74AHCT1G125<br/>3.3→5 V"]
    LDO["U8/U9 2.8 V / 1.2 V<br/>camera LDOs"]
    SD["microSD<br/>(SDMMC 1-bit)"]
    DIV["VBAT divider<br/>1 M / 470 k"]
  end
  TFT["3.5″ IPS ST7796<br/>480×320 SPI"]
  OLED["0.91″ SSD1306<br/>green window"]
  CAM["OV2640<br/>rear camera"]
  SPK["8 Ω speaker"]
  LEDM["8× SK6812MINI-E<br/>dome ×3, R/Y/G, red dots ×2"]
  subgraph COVER["COVER DAUGHTERBOARD (right flip cover)"]
    KP["U11 TCA8418<br/>4×4 matrix"]
    KEYS["0–9, 2 white, 2 dark keys"]
    LEDC["yellow LED + 3-LED<br/>exterior strip"]
  end

  AA --> RPP --> SW1
  USB --> RPP
  SW1 --> BB3 & BB5
  BB3 --> ESP & EXP & HALL & OLED & LS & DIV
  LS --> TFT & SD & LDO --> CAM
  BB5 --> AMP --> SPK
  BB5 --> LVL --> LEDM --> LEDC
  ESP <-->|"SPI"| TFT
  ESP <-->|"SDMMC"| SD
  ESP <-->|"DVP 8-bit + SCCB"| CAM
  ESP -->|"I²S"| AMP
  ESP <-->|"I²C 0x20/0x34/0x3C"| EXP & OLED & KP
  KP --- KEYS
  HALL --> EXP
  EXP -->|"rail enables"| LS & BB5
  ESP -.->|"8-wire harness through hollow hinge tube"| COVER
```

### 1.1 Power domains

| Domain | Source | On in deep sleep? | Loads |
|---|---|---|---|
| `VIN_SYS` | Battery via Q1, or USB via D1 | — | Both converters, VBAT divider |
| `3V3_AO` | U2 TPS63060 (3.3 V), EN from SW1 | **Yes** | ESP32-S3, TCA9555, TCA8418 (over the hinge), SSD1306 (in sleep mode), DRV5032, I²C pull-ups |
| `3V3_SW` | Q2 load switch from `3V3_AO`, gate driven by TCA9555 P13 | No | TFT module, microSD, camera (DOVDD + LDOs) |
| `5V_SW` | U3 TPS63060 (5.0 V), EN driven by TCA9555 P14 | No | MAX98357A, level shifter, all 12 LEDs |

**Back-power rule (firmware must enforce):** before turning `3V3_SW` or `5V_SW` off, set every ESP32 pin that connects to those loads to input with no pull-ups, or drive it low. That covers camera, SD, TFT, I²S and LED data. Also drive `CAM_PWDN` and `TFT_RST` low. Otherwise the logic pins feed current backwards into the unpowered chips.

---

## 2. Power system (alkaline only — no LiPo, no charging)

### 2.1 Schematic intent

```
 BAT+ ──JST-PH──► Q1 (AO3401A, D→S) ──┬──► VIN_SYS ──► 220 µF bulk ──► U2 (3V3_AO) & U3 (5V_SW)
                     G                │
                     │                └─ R 1 MΩ / 470 kΩ ─► GPIO1 (VBAT_SENSE, 100 nF to GND)
         VBUS ─10 k──┤
                    100 k
                     │
                    GND
 VBUS ──► F1 PTC 0.5 A ──► D1 B5819W ──► VIN_SYS
 SW1 (slide): VIN_SYS ──100 k──► U2.EN  (1 MΩ pull-down)   ── OFF = both converters disabled
 U3.EN ◄── TCA9555 P14 (100 kΩ pull-down: 5 V stays off at reset)
```

### 2.2 Reverse-polarity protection (Q1)

The P-MOSFET's drain goes to the battery + terminal and its source to `VIN_SYS`. With the cells inserted correctly, the body diode conducts first. That pulls the source up, $V_{GS} \approx -V_{BAT}$, and the channel turns fully on (≈ 60 mΩ, ≈ 18 mV drop at 300 mA). With the cells reversed, the drain is negative, the FET stays off, and the body diode is reverse-biased. Nothing downstream ever sees a negative voltage. $|V_{GS}| \le 6.4\ \text{V}$, well inside the AO3401A's ±12 V rating.

### 2.3 USB isolation (no charging, ever)

USB VBUS reaches `VIN_SYS` only through **F1 (0.5 A PTC) and D1 (B5819W Schottky)**. That lets you flash firmware with no batteries fitted, and `VIN_SYS` can never push current back into the USB host.

A conducting MOSFET passes current in both directions, so Q1 alone would let USB charge the alkalines whenever $V_{BUS} - V_F > V_{BAT}$. To prevent this, **Q1's gate is tied to VBUS** (10 kΩ from VBUS, 100 kΩ to GND):

| Condition | Q1 gate | Q1 state | Result |
|---|---|---|---|
| Batteries only | 0 V | ON | Low-loss battery path |
| USB + weak batteries ($V_{BAT} < 4.6$ V) | ≈ 5 V ≥ source | OFF; body diode reverse-biased | USB powers the device. **Zero current into the cells** |
| USB + fresh batteries ($V_{BAT} > 4.6$ V) | ≈ 5 V < source | Body diode / partly on, current flows *from* the cells | Cells discharge normally. D1 blocks back-feed into USB |
| Cells reversed, with or without USB | 0 V or 5 V | OFF | Protected |

### 2.4 Converters

| Ref | Part | Output | Mode notes |
|---|---|---|---|
| U2 | TPS63060DSCR | 3.3 V (always on while SW1 is ON) | Works in buck or buck-boost from 3.6 to 6.4 V. Power-save mode at light load. Input quiescent current 30 µA typ. |
| U3 | TPS63060DSCR | 5.0 V (switched) | Boosts when $V_{IN} < 5$ V and bucks when above. Shutdown current 0.3 µA typ. |

Both use the datasheet's typical application circuit with a 1.5 µH inductor (≥ 3 A saturation, shielded 4×4 mm), and `PS/SYNC` tied high for power-save mode. Resistor values for the feedback divider are fixed in Stage 2. Specs from the [TPS63060 datasheet](https://ti.com/document-viewer/lit/html/SLVSA92C/GUID-5E5A1F79-D941-4B02-BD2F-391D712C9608) and [TI product page](https://www.ti.com/product/tps63060).

**Power switch:** SW1 drives the converters' **EN pins**, not the battery current. A 6 mm slide switch is rated only ≈ 0.3 A, and a depleted pack can draw ≈ 1 A during a Wi-Fi burst. With SW1 OFF, the total drain is ≈ 5 µA (two converters in shutdown plus the divider), which is far below alkaline self-discharge.

### 2.5 Battery-level monitor

$$V_{ADC} = V_{BAT}\cdot\frac{470\ \text{k}\Omega}{1\ \text{M}\Omega + 470\ \text{k}\Omega} \approx 0.32\,V_{BAT}$$

The divider gives 2.05 V at 6.4 V and 1.15 V at 3.6 V, both inside the ESP32-S3 ADC range at 11 dB attenuation. A 100 nF capacitor across the bottom resistor supplies the ADC's sampling charge. Continuous drain is $\frac{6.4}{1.47\,\text{M}\Omega} \approx 4.4\ \mu\text{A}$. Firmware uses factory-calibrated `adc_cali` readings averaged over 64 samples, read while the 5 V rail is idle.

**Alkaline percentage table** (per-cell voltage under a light load of about 120 mA, from typical AA discharge curves; firmware interpolates):

| V/cell | 1.45 | 1.35 | 1.25 | 1.18 | 1.10 | 1.00 | 0.90 |
|---|---|---|---|---|---|---|---|
| % shown | 100 | 80 | 55 | 35 | 15 | 5 | 0 |

**Thresholds:** below 4.40 V (1.10 V/cell) firmware shows a low-battery warning, dims the LEDs and caps volume. At 4.00 V it refuses camera scans. At 3.60 V it saves state and goes to deep sleep, with lid-open wake disabled until the voltage recovers.

### 2.6 Power budget

The assumptions are listed in each row. Input power is $P_{in} = \frac{P_{3V3}+P_{5V}}{\eta}$ with a converter efficiency $\eta \approx 0.88$. Battery current is quoted at a mid-life $V_{BAT}=4.8$ V.

| Load (rail) | Browse (mA) | Voice/cry (mA) | Camera scan + Wi-Fi (mA) |
|---|---|---|---|
| ESP32-S3 @ 240 MHz + PSRAM (3V3) | 70 | 75 | 180 avg (≈ 350 TX peaks) |
| TFT logic + backlight, 50 % PWM; 90 % during scan (3V3) | 45 | 45 | 65 |
| OLED, about 30 % pixels lit (3V3) | 8 | 8 | 8 |
| microSD (3V3) | 3 | 15 | 3 |
| OV2640 SVGA JPEG (3V3) | 0 | 0 | 70 |
| Expanders, Hall, divider (3V3) | 1 | 1 | 1 |
| **3V3 subtotal** | **127 mA → 0.42 W** | **144 mA → 0.48 W** | **327 mA → 1.08 W** |
| 12 LEDs (5V) | 15 (dome breathing at 10 %) | 50 (voice-synced pulses) | 80 (dome at full cyan) |
| MAX98357A + 8 Ω speaker (5V) | 2 (idle) | 120 (≈ 0.5 W average audio) | 2 |
| **5V subtotal** | **17 mA → 0.09 W** | **170 mA → 0.85 W** | **82 mA → 0.41 W** |
| **Battery input** $P_{in}$ | **0.58 W (≈ 120 mA)** | **1.51 W (≈ 315 mA)** | **1.69 W (≈ 352 mA)** |

**Runtime.** Moderate-drain AA alkalines deliver about 2.0 Ah per cell down to 0.9 V at an average of about 1.2 V. Usable pack energy is therefore

$$E \approx 4 \times 1.2\ \text{V} \times 2.0\ \text{Ah} = 9.6\ \text{Wh}$$

| Usage profile | Average $P_{in}$ | Runtime $t = \frac{E}{\bar P}$ |
|---|---|---|
| Browsing only | 0.58 W | ≈ 16 h |
| Mixed: 70 % browse, 20 % voice, 10 % scan | $0.7(0.58)+0.2(1.51)+0.1(1.69) \approx 0.88$ W | **≈ 11 h** |
| Continuous scanning | 1.69 W | ≈ 5.5 h |

**Deep sleep** (lid closed or idle timeout, SW1 ON):

| Item | Current at 3.3 V |
|---|---|
| ESP32-S3 module, ext1 wake, RTC peripherals off | ≈ 8 µA |
| TCA9555 standby | ≈ 1 µA |
| TCA8418 idle, waiting for a key press | ≈ 3–10 µA 🔶 (confirm against datasheet) |
| SSD1306 in display-off / charge-pump-off mode | ≤ 10 µA |
| DRV5032FB at 5 Hz sampling | ≈ 0.5 µA |
| **Subtotal at 3V3_AO** | **≈ 25–30 µA** |

At the battery that adds up to U2's input quiescent current (≈ 30 µA) plus the 3.3 V load reflected through light-load efficiency (≈ 25 µA) plus the divider (4.4 µA), for **≈ 60 µA total**. That gives $\frac{2000\ \text{mAh}}{0.06\ \text{mA}} \approx 33{,}000\ \text{h} \approx 3.8$ years, so standby life is limited by the cells' shelf life, not by the device. With SW1 OFF the drain is ≈ 5 µA.

**Peak-current rule.** The worst case would be Wi-Fi TX, the camera and loud audio all at once, about 4.5 W in. From a depleted pack (3.6 V, ≈ 1 Ω total cell resistance) that would sag the rail by more than 1 V. Firmware therefore **never plays audio or runs LEDs above 30 % during an HTTPS upload**. It sequences capture → upload → speak, and caps the amplifier at about 1 W. A 220 µF bulk capacitor on `VIN_SYS` covers the 2–3 ms TX bursts.

---

## 3. ESP32-S3 GPIO allocation

The N16R8 module reserves GPIO26–32 for flash and GPIO33–37 for octal PSRAM. That leaves **31 usable pins**, not counting USB on GPIO19/20. **30 are assigned and 1 (GPIO14) is spare**, broken out to a test pad.

| GPIO | Net | Dir | Notes / strapping |
|---|---|---|---|
| 0 | `TFT_CS` | O | **Strap**: must be high at boot. 10 kΩ pull-up to 3V3_AO. The TFT is unpowered at boot, so it cannot pull this pin. The BOOT pad (SW10) shorts it low for USB-download recovery |
| 1 | `VBAT_SENSE` | AI | ADC1_CH0 |
| 2 | `KEY_INT` | I | TCA9555 INT ⊕ TCA8418 INT (both open-drain, wired-OR), 10 kΩ pull-up. **ext1 wake, ANY_LOW** |
| 3 | `LED_DATA` | O | Through U7 (74AHCT1G125) to the SK6812 chain. 100 kΩ pull-down. JTAG strap pin; ignored unless the eFuse is burned |
| 4 | `CAM_SIOD` | IO | Camera SCCB on its own pins, with pull-ups on 3V3_SW. This prevents back-feeding through I²C (§1.1) |
| 5 | `CAM_SIOC` | O | |
| 6 | `CAM_VSYNC` | I | Camera pin map follows the proven Freenove ESP32-S3-WROOM CAM layout |
| 7 | `CAM_HREF` | I | |
| 8 | `CAM_Y4` (D2) | I | |
| 9 | `CAM_Y3` (D1) | I | |
| 10 | `CAM_Y5` (D3) | I | |
| 11 | `CAM_Y2` (D0) | I | |
| 12 | `CAM_Y6` (D4) | I | |
| 13 | `CAM_PCLK` | I | |
| 14 | *spare* | — | Test pad TP14 (ADC2_CH3) |
| 15 | `CAM_XCLK` | O | 20 MHz from LEDC |
| 16 | `CAM_Y9` (D7) | I | |
| 17 | `CAM_Y8` (D6) | I | |
| 18 | `CAM_Y7` (D5) | I | |
| 19 | `USB_D−` | IO | Native USB-Serial/JTAG through USBLC6-2 ESD protection |
| 20 | `USB_D+` | IO | |
| 21 | `TFT_DC` | O | |
| 38 | `SD_CMD` | IO | SDMMC 1-bit at 40 MHz. 10 kΩ pull-ups on 3V3_SW (D1–D3 also pulled up) |
| 39 | `SD_CLK` | O | |
| 40 | `SD_D0` | IO | |
| 41 | `TFT_MOSI` | O | SPI2 via GPIO matrix, 80 MHz |
| 42 | `TFT_SCK` | O | |
| 43 | `I2C_SDA` | IO | Shared with U0TXD. The ROM boot log toggles SDA while SCL is idle, which produces only START/STOP conditions and is harmless. **Console must be USB-CDC** |
| 44 | `I2C_SCL` | O | Shared with U0RXD. 4.7 kΩ pull-ups on both lines to 3V3_AO. 400 kHz |
| 45 | `I2S_DOUT` | O | **Strap** (VDD_SPI): must be low at boot. 100 kΩ pull-down, and the amplifier input does not drive this pin |
| 46 | `TFT_BL` | O | LEDC PWM at 20 kHz. **Strap**, but only matters when GPIO0 is low. 100 kΩ pull-down, so the backlight is off at reset |
| 47 | `I2S_BCLK` | O | |
| 48 | `I2S_LRCLK` | O | |

### 3.1 TCA9555 I/O expander (mainboard, I²C 0x20, on 3V3_AO)

| Pin | Net | Dir | Notes |
|---|---|---|---|
| P00–P03 | `BTN_UP/DOWN/LEFT/RIGHT` | I | D-pad. 10 kΩ pull-ups to 3V3_AO, switch to GND |
| P04 | `BTN_A` | I | Large circular action/scan button |
| P05 | `BTN_VOICE` | I | Red pill |
| P06 | `BTN_REG` | I | Blue pill (Registered toggle) |
| P07 | `BTN_MENU` | I | Small red indicator button under the speaker grille |
| P10 | `LID_N` | I | DRV5032FB push-pull output, low when the lid is closed (magnet present) |
| P11 | `SD_DET_N` | I | Pull-up goes to **3V3_SW**, so it reads low in sleep and causes no wake or leakage |
| P12 | `VBUS_DET` | I | 100 k / 200 k divider from VBUS. Plugging in USB wakes the device |
| P13 | `EN_3V3_SW_N` | O | Gate of Q2. 100 kΩ pull-up keeps the rail off at power-on reset (POR) |
| P14 | `EN_5V` | O | U3 EN. 100 kΩ pull-down keeps the rail off at POR |
| P15 | `CAM_PWDN` | O | High = sensor standby. Held low whenever 3V3_SW is off |
| P16 | `TFT_RST_N` | O | Held low whenever 3V3_SW is off |
| P17 | *spare* | — | Test pad |

### 3.2 TCA8418 keypad controller (cover board, I²C 0x34)

The keys sit in a 4 × 4 matrix (ROW0–3 × COL0–3) with 2 positions unused. The TCA8418 scans and debounces the keys in hardware and queues events in a 10-deep FIFO, so firmware cannot miss a key press. ([LCSC C138713](https://www.lcsc.com/product-image/C138713.html) — one LCSC mirror marks the TCA8418 as "not recommended for new designs". 🔶 Stage 2 will lay out a TCA9555-based matrix footprint as a fallback.)

| | COL0 | COL1 | COL2 | COL3 |
|---|---|---|---|---|
| **ROW0** | 1 | 2 | 3 | 4 |
| **ROW1** | 5 | 6 | 7 | 8 |
| **ROW2** | 9 | 0 | WHITE_L (Back) | WHITE_R (OK) |
| **ROW3** | DARK_1 (Mode) | DARK_2 (Scan) | — | — |

### 3.3 Hinge harness (8 conductors, JST-SH 1.0 mm on the mainboard, soldered pads on the cover)

| Pin | Signal | Notes |
|---|---|---|
| 1 | `3V3_AO` | TCA8418 supply, < 1 mA |
| 2 | `GND` | |
| 3 | `I2C_SDA` | |
| 4 | `I2C_SCL` | |
| 5 | `KEY_INT` | TCA8418 INT, open-drain, wired-OR on the mainboard |
| 6 | `5V_SW` | Cover LEDs, ≤ 150 mA at full white |
| 7 | `LED_DATA_C` | DOUT of the last mainboard LED (#8) |
| 8 | `GND` | LED current return |

The wires are 28–30 AWG silicone, ≈ 0.75 mm OD each, for a bundle of about 2.6 mm. That passes through a stainless tube with 4.57 mm ID (§5.3).

### 3.4 LED chain (one GPIO, 12 LEDs, 5 V)

| # | Location | Part | Board / side | Role |
|---|---|---|---|---|
| 1–3 | Behind the cyan scanner dome | SK6812MINI-E (reverse-mount, shines through a PCB cut-out) | Mainboard / SMD side faces rear | Cyan glow, scan sweep, voice pulse |
| 4–6 | Red, yellow, green status lenses | SK6812MINI-E | Mainboard | Flash in sync with voice and scan |
| 7–8 | Two red dots above the screen | SK6812MINI-E | Mainboard | "Talking" indicators |
| 9 | Yellow indicator lens, cover inner face | SK6812MINI-E (shines inward through cut-out) | Cover / SMD on outer side | Notification / keypad-buffer status |
| 10–12 | Exterior LED strip on the closed cover | WS2812B-2020 (top-emitting, faces outward) | Cover / SMD on outer side | Open/close sweep, low-battery blink |

Brightness is capped in firmware: 25 % default, 60 % maximum. Full white on all 12 LEDs would be 720 mA, which neither the battery nor the hinge wire is sized for.

---

## 4. Board-level summary (input to Stage 2)

| Board | Size 🔶 | Layers | SMD side | THT side |
|---|---|---|---|---|
| **Mainboard** | ≈ 110 × 158 mm, shaped to the body | 4 (signal / GND / power / signal) for camera DVP and USB integrity | **Rear** (faces battery and back shell): ESP32-S3, converters, amp, expander, SD, USB-C, FPC, JST, SK6812MINI-E ×8 (reverse-mount) | **Front**: 8 tactile switches (6×6×7 mm), TFT header, OLED header |
| **Cover daughterboard** | ≈ 104 × 112 mm | 2 | **Outer** (faces cover's outer shell): TCA8418, SK6812MINI-E, WS2812B-2020 ×3, passives, harness pads | **Inner**: 14 tactile switches |

**Keep-outs:** No parts taller than 1.0 mm on the mainboard rear inside the battery-bay footprint (the bay floor sits 1.4 mm behind the PCB). The ESP32-S3 antenna sits at the **top edge**, outside any copper or battery area, with ≥ 15 mm clearance and no ground pour. The antenna faces a plastic-only region of the shell beside the dome.

---

## 5. Mechanical envelope 🔶 (preliminary; `PCB_DIMENSIONS.json` will supersede it)

**Coordinate system:** the origin is at the bottom-left corner of the main body's front face. +X points right, +Y up, and +Z out of the front face toward the user, so the inside of the body is at negative Z. Units are mm.

### 5.1 Overall form

| Part | W × H × D | Notes |
|---|---|---|
| Main (left) body | **118 × 166 × 30** | Pokédex red. The top band (Y 128–166) stays visible when the device is closed and carries the dome and R/Y/G lights |
| Flip cover (right) | **118 × 128 × 13** | Hinged on the main body's **right edge (X = 118)**. It swings right to open; when closed it covers the screen and controls. The free top corner has a 22 mm × 45° chamfer that matches a step in the main body |
| Closed stack | 118 × 166 × ≈ 44 | Includes a 1 mm closing lip |
| Mass 🔶 | ≈ 330 g with 4 × AA (≈ 92 g) | |

### 5.2 Z-stack of the main body

| Z (mm) | Layer |
|---|---|
| 0 to −2.0 | Front plate (Matte Black bezel inserts in the red plate) |
| −2.0 to −7.5 | TFT module (glass + backlight + PCB) in a front-plate pocket |
| −7.5 to −10.0 | Header spacer (low-profile socket strip) |
| −10.0 to −11.6 | **Mainboard** (THT switches on the front; caps have 8 mm plungers) |
| −11.6 to −15.0 | SMD components: ESP32 (3.1 mm) and USB-C (3.3 mm) placed **above** the battery zone |
| −13.0 to −27.5 | **4 × AA bay** (flat row, Ø14.5 mm cells), lower-rear region only |
| −27.5 to −30.0 | Battery door / rear shell |

### 5.3 Key positions (front face unless noted)

| Feature | Centre (X, Y) | Size | Notes |
|---|---|---|---|
| Scanner dome | (25, 146) | Ø32 lens, Ø40 silver ring | Translucent cyan diffuser plus optional clear acrylic dome. 3 LEDs behind a 10 mm light cavity |
| R / Y / G lights | (52, 154) / (62, 154) / (72, 154) | Ø5 | Coloured translucent light pipes |
| Power slide switch | Top edge, X = 96 | 8 × 4 slot | |
| Screen window | (59, 91) | 75 × 51 (active area 73.4 × 49.0) | Black bezel plate 104 × 70 |
| Red indicator dots | (52, 121) / (66, 121) | Ø2.5 | Inside the bezel, above the window |
| Speaker grille | (42, 59) | 22 × 7 slots | 28 mm speaker sits in front of the mainboard |
| Red indicator button (MENU) | (76, 59) | Ø6 | |
| Large action button (A / SCAN) | (22, 28) | Ø22 | Matte Black |
| Red pill (VOICE) / blue pill (REG) | (50, 42) / (78, 42) | 22 × 7 | |
| Green OLED window | (64, 24) | 30 × 11 | Translucent green filter over the white OLED |
| D-pad | (98, 24) | 28 × 28 cross | Matte Black |
| Battery bay (rear) | (59, 36) | 64 × 60 opening | Door with one M2.5 screw into a brass insert, plus 2 hook tabs |
| Camera (rear) | (59, 146) | Ø8 lens, Ø16 bezel | Above the battery bay; 40 mm FPC to the mainboard |
| USB-C (left side wall) | Y = 112, Z = −13 | 9.5 × 3.8 slot | |
| microSD (left side wall) | Y = 92, Z = −13 | 13 × 2.5 slot | Push-push |
| Hinge axis | X = 118, Z = −4 | Ø6.35 tube | Y 4 – 124 |
| Latch magnets | Main (4, 64) ↔ cover free edge | 1/4″ × 1/4″ N45 | |
| Lid-sense magnet / Hall IC | Main (4, 100) | | ≥ 30 mm from the latch magnet, which never moves relative to the Hall IC |

### 5.4 Hollow-core steel-pin barrel hinge

The hinge pin is a **stainless tube, 1/4″ OD × 0.18″ (4.57 mm) ID**, about 120 mm long. It passes through four printed knuckles: K1 (body, top), K2 (cover), K3 (body) and K4 (cover, bottom).

- K1 is **fixed to the tube** with a press fit and a drop of CA glue. The cover knuckles K2 and K4 rotate on the tube with 0.2 mm clearance.
- The harness enters the **top open end** of the tube through a printed elbow channel in K1, runs inside the tube, and leaves the **bottom open end** through an elbow in K4 into the cover.
- Opening the cover through 180° only **twists** the bundle along about 110 mm of length. The wires never bend at a sharp radius, and the tube needs no cross-drilling.

### 5.5 Cover inner face (cover coordinates with the cover open; X = 0 at the hinge)

| Feature | Centre (X, Y) | Size |
|---|---|---|
| Decorative black panel | (59, 110) | 92 × 18 |
| Blue keypad, 2 rows × 5 (1–5 / 6–9, 0) | X = 21, 40, 59, 78, 97; Y = 88 and 73 | 15 × 11 keys |
| White square keys (Back / OK) | (33, 52) / (55, 52) | 13 × 13 |
| Yellow LED lens | (82, 52) | Ø5 |
| Dark mode keys (MODE / SCAN) | (35, 30) / (83, 30) | 32 × 8 |
| Exterior LED strip (outer face) | (59, 112) | 44 × 3 slit, 3 LEDs |

---

## 6. UI design (LVGL 9, 480 × 320 landscape)

### 6.1 Visual language (from the web app screenshots)

| Token | Value | Use |
|---|---|---|
| `shell_red` | `#D7263D` | Frames, headers |
| `lcd_green` | `#C5D6A1` with a 1 px dot-matrix overlay | Screen background (matches the web app's pages) |
| `lcd_ink` | `#1D2B17` | Text, 2 px tile borders |
| `lcd_dim` | `#6E7F57` | Secondary text ("No.001") |
| `accent_blue` | `#3D6EBF` | Buttons, selection |
| `accent_yellow` | `#F3C63F` | "Registered" badge |
| `scan_cyan` | `#36C5F0` | Scan mode, voice waveform |
| Type colours | The 18 standard type colours as 10 px squares | Same as the web app's type chips |
| Fonts | **Press Start 2P** (OFL) for headings, **VT323** (OFL) for body | Converted with `lv_font_conv` at 8/12/16/24 px |

Pixel sprites are drawn at **2× nearest-neighbour scale** (96 → 192 px) to keep them crisp.

### 6.2 Screens (wireframes)

**INDEX** (mirrors the web app's "National Index" spread; 6 tiles per page)
```
┌──────────────────────────────────────────────────────────────┐
│ NATIONAL INDEX            TYPE:Any GEN:All     1–6 / 1025   │  ← header (red)
│ ·········································································│
│ ┌────────────┐ ┌────────────┐ ┌────────────┐                │
│ │No.001      │ │No.002      │ │No.003      │                │
│ │  [sprite]  │ │  [sprite]  │ │  [sprite]  │   ★ = registered│
│ │ Bulbasaur ★│ │  Ivysaur   │ │  Venusaur  │                │
│ │   ■ ■      │ │   ■ ■      │ │   ■ ■      │                │
│ └────────────┘ └────────────┘ └────────────┘                │
│ ┌────────────┐ ┌────────────┐ ┌────────────┐                │
│ │No.004 ...  │ │No.005 ...  │ │No.006 ...  │                │
│ └────────────┘ └────────────┘ └────────────┘                │
│ PAGE 1/171   ◄► page  ▲▼ row  A open  hold-A random          │
└──────────────────────────────────────────────────────────────┘
```
**ENTRY** has four tabs. The MODE key (DARK_1) or D-pad ◄► cycles through them. Each tab is described below.

| Tab | Contents |
|---|---|
| **INFO** | 2× sprite · `No.025` · name · genus ("Mouse Pokémon") · type chips · height (m) and weight (kg) · abilities (hidden ability marked) · flavour text in a scrolling box · `REGISTERED ✓/—` badge |
| **STATS** | Six horizontal bars (HP/Atk/Def/SpA/SpD/Spe) scaled to 255, with base-stat total and numeric values. Bars animate in from 0 |
| **MOVES** | Scrollable list: level / move name / type chip / power / accuracy. Filter cycles through Level-up → TM → Egg (blue pill held) |
| **EVO** | Evolution chain shown as horizontal sprite nodes with method labels (`Lv.16`, `Thunder Stone`, `Friendship`). Up/Down picks a node; A jumps to it |

```
┌──────────────────────────────────────────────────────────────┐
│ No.025  PIKACHU                       [INFO]STATS MOVES EVO  │
│ ┌──────────┐  Mouse Pokémon            ■ ELECTRIC            │
│ │          │  HT 0.4 m   WT 6.0 kg                           │
│ │ [sprite] │  ABIL Static / Lightning Rod (H)                │
│ │   2×     │ ┌──────────────────────────────────────────────┐│
│ └──────────┘ │ flavour text (scrolls while voice plays)     ││
│  ★ REGISTERED│ ▁▃▅▇▅▃▁▃▅▇▅▃▁  ← live voice waveform          ││
│              └──────────────────────────────────────────────┘│
│ B index  ◄► tab  VOICE read  REG toggle  0-9 jump            │
└──────────────────────────────────────────────────────────────┘
```

**KEYPAD OVERLAY** appears from any screen when a digit is pressed:
```
                ┌───────────────────────┐
                │  JUMP TO No. 0 2 5 _  │   OK = go · BACK = ⌫ · auto-go 1.5 s
                │  ▸ Pikachu            │   (live name preview from index)
                └───────────────────────┘
```
Digits fill a 4-digit buffer (1–1025). The overlay jumps on OK, on the 4th digit, or after 1.5 s of inactivity once the buffer holds a valid number. A number above 1025 shakes the box and lights the yellow LED red.

**MENU** (red indicator button) is a list of the web app's controls:
`Search name (T9 multi-tap on keypad) · Type filter · Gen filter (1–9 via keypad) · Sort (No./Name/Height/Weight/BST) · Registered only · Random · Sound On/Off & volume · Brightness · Wi-Fi setup · Sleep timeout · Battery & about`

**SCAN** (DARK_2, or hold the large button for 1 s):
```
┌──────────────────────────────────────────────────────────────┐
│ SCANNING…  ◜◝ ◟◞        [live 320×240 preview, centred]     │
│              ┌───────────────────────┐                       │
│              │                       │  A = capture          │
│              │   [ camera preview ]  │  B = cancel           │
│              │                       │                       │
│              └───────────────────────┘                       │
│ ▕██████████░░░░░░▏ uploading…  (dome sweeps cyan)            │
└──────────────────────────────────────────────────────────────┘
```
The result card shows `IDENTIFIED: No.025 Pikachu · 92 %`, auto-opens the ENTRY screen, and plays the voice readout. If there is no match, it shows `NO POKÉMON DETECTED` and the reason, and blinks the red status LED.

**OLED status line (128 × 32)**
```
No.025 ★  INFO      ▮▮▮▯ 72%
♪ ON   WiFi ▂▄▆    REG 152/1025
```

### 6.3 Control map

| Control | Short press | Long press (≥ 1 s) |
|---|---|---|
| D-pad | Navigate (Index: ◄► page, ▲▼ row) | Repeat |
| Large round button | **A**: select / open | **Random** entry (matches the web app's "A RANDOM") |
| Red pill | **VOICE**: play/stop readout | Play cry only |
| Blue pill | **REG**: toggle Registered/Caught | Cycle the moves filter (Moves tab) |
| Red indicator button | **MENU** | Mute / unmute |
| 0–9 (cover) | Keypad jump (T9 letters in Search) | — |
| White left | **BACK** (B / ⌫; returns to Index, like "B INDEX") | Home (Index page 1) |
| White right | **OK** / confirm | — |
| Dark 1 | **MODE**: INFO → STATS → MOVES → EVO | Previous tab |
| Dark 2 | **SCAN** | Re-scan the last photo |
| Lid close / open | Sleep / wake | — |

### 6.4 State machine

```mermaid
stateDiagram-v2
  [*] --> Boot
  Boot --> Sleep: lid closed
  Boot --> Index: lid open (splash 1.2 s, LED sweep)
  Index --> Entry: A / OK
  Entry --> Index: BACK
  Entry --> Entry: MODE (Info→Stats→Moves→Evo) / ◄► / jump via Evo
  Index --> KeypadOverlay: digit
  Entry --> KeypadOverlay: digit
  KeypadOverlay --> Entry: OK / 4th digit / 1.5 s
  KeypadOverlay --> Index: BACK on empty buffer
  Index --> Menu: MENU
  Entry --> Menu: MENU
  Menu --> Index: apply filter / sort / search
  Menu --> Settings
  Settings --> Menu: BACK
  Index --> ScanPreview: SCAN
  Entry --> ScanPreview: SCAN
  ScanPreview --> Uploading: A (capture JPEG)
  ScanPreview --> Index: BACK
  Uploading --> ScanResult: HTTP 200
  Uploading --> ScanError: timeout / no Wi-Fi / refusal
  ScanResult --> Entry: auto 1.5 s (plays voice)
  ScanError --> ScanPreview: A retry
  Entry --> Speaking: VOICE
  Speaking --> Entry: end / VOICE
  state "Any awake state" as Any
  Any --> Sleep: lid closed / idle 90 s
  Any --> LowBattery: V_bat < 3.6 V
  Sleep --> Boot: KEY_INT (lid open, key, USB)
  LowBattery --> [*]: save state, deep sleep
```

Idle behaviour: after 30 s with no input the backlight dims to 15 %. After 90 s (configurable from 30 s to 10 min) the device deep-sleeps. Wake returns to the last screen, which is restored from RTC memory and NVS.

---

## 7. Firmware architecture (input to Stage 5)

### 7.1 Stack

| Layer | Choice |
|---|---|
| Build | PlatformIO, `espressif32` platform, Arduino-ESP32 3.x core (ESP-IDF 5.x). `arduino-cli` build kept in CI for verification |
| Console | **USB-CDC on boot** (`ARDUINO_USB_CDC_ON_BOOT=1`), because UART0 pins are the I²C bus |
| Display | LovyanGFX (ST7796, SPI DMA) feeding LVGL 9 with two 480 × 40 partial buffers in internal RAM; sprite caches in PSRAM |
| Camera | `esp32-camera` (SVGA JPEG for upload, QVGA RGB565 for preview) |
| Audio | I²S standard mode, 16 kHz mono WAV streamed from SD. An RMS envelope at 30 Hz drives the waveform widget and LEDs |
| Input | Interrupt-driven task on `KEY_INT`: drains the TCA8418 FIFO and diffs the TCA9555 port |
| LEDs | RMT-driven SK6812 (GRB) with an effect engine (breath, sweep, voice-sync, blink) |
| Net | WiFiManager captive portal for setup. `HTTPClient` + `WiFiClientSecure` with a pinned root CA bundle |
| Storage | microSD (FAT32) for content; NVS for settings, the Registered bitset (1025 bits = 129 bytes) and the API key |
| Power | `pm_manager`: rail sequencing, back-power-safe pin parking, ext1 wake, battery sampling |

FreeRTOS tasks: `ui` on core 1 (prio 5), `audio` on core 0 (prio 6), `input` on core 0 (prio 7), `led` on core 0 (prio 3), `net` on core 0 (prio 4, created on demand).

### 7.2 SD card content layout (generated by `tools/build_sd.py` on your PC, from PokeAPI)

```
/dex/index.bin          1025 × 48-byte records: id, name[16], type1, type2, gen, height_dm,
                         weight_hg, bst, color, flags  → loaded to PSRAM for search/sort/filter
/dex/0025.json          full entry (schema below)
/sprite/0025.bin        96×96 LVGL RGB565A8 (27.6 KB), drawn 2×
/cry/0025.wav           16 kHz mono PCM
/voice/0025.wav         pre-rendered readout: "Pikachu. The Mouse Pokémon. <flavour text>"
/ui/                    fonts, frame graphics, boot chime
```

The 1025 entries total roughly 400 MB, which fits a 16 GB card easily. The voice files can come from any offline TTS engine on your PC; the script defaults to Piper, which is open-source.

### 7.3 Entry schema (`/dex/NNNN.json`)

```json
{
  "id": 25, "name": "Pikachu", "genus": "Mouse Pokémon", "gen": 1,
  "types": ["electric"], "height_m": 0.4, "weight_kg": 6.0,
  "abilities": [{"name": "Static", "hidden": false}, {"name": "Lightning Rod", "hidden": true}],
  "stats": {"hp": 35, "atk": 55, "def": 40, "spa": 50, "spd": 50, "spe": 90},
  "evolution": [{"id": 172, "name": "Pichu"},
                {"id": 25, "name": "Pikachu", "method": "Friendship"},
                {"id": 26, "name": "Raichu", "method": "Thunder Stone"}],
  "moves": [{"name": "Thunder Shock", "type": "electric", "method": "level", "level": 1,
             "power": 40, "acc": 100}],
  "flavor": "<short flavour text from PokeAPI>"
}
```

The **Registered / Caught** flag lives in NVS, not on the SD card, so it survives a card swap.

### 7.4 AI camera identification

The camera captures an 800 × 600 JPEG (quality 12, ≈ 40–60 KB). Firmware base64-encodes it in PSRAM and sends **one** HTTPS request to the Claude Messages API. The ESP32 has no official SDK, so this is raw HTTP with these headers: `x-api-key`, `anthropic-version: 2026-10-21`, and `anthropic-beta: server-side-fallback-2026-07-01`.

| Field | Value |
|---|---|
| `model` | `claude-opus-5-5`. Configurable in Settings / NVS as `AI_MODEL` |
| `output_config` | `{"effort": "low", "format": {json_schema}}` |
| JSON schema | `{"match": bool, "dex_id": int, "name": string, "confidence": number, "reason": string}` |
| Prompt | The photo, plus: "Identify which single Pokémon (National Dex 1–1025) is depicted (card, toy, figure, screen or drawing). If none, match=false." |
| `fallbacks` | `"default"`. If the model declines (`stop_reason: "refusal"`), the API retries server-side on a fallback model. The firmware still checks `stop_reason` before parsing |
| `max_tokens` | 2048, which leaves room for thinking. Thinking is always on with this model and `effort: low` keeps it short |
| Cost | Image ≈ 640 input tokens, plus ≈ 150 prompt tokens, plus ≈ 300–600 output tokens. At $4 input / $20 output per million tokens that is **≈ $0.01–0.02 per scan** |
| Key storage | Entered once over the USB serial CLI (`setkey sk-ant-…`) and stored in NVS. Never written to the repo. 🔶 Optional: route through your own relay or cloud function so the key never sits on the device |

If `confidence < 0.6`, the result screen offers the top match but does not auto-register it.

### 7.5 LED and voice synchronisation

The audio task computes the RMS of each 512-sample block, about 31 Hz at 16 kHz, and publishes it on a queue.

| LED group | Behaviour while audio plays |
|---|---|
| Dome | Brightness = 20 % + 80 % × envelope |
| R/Y/G and red dots | Light in sequence when the envelope exceeds 3 thresholds (the anime "talking" chatter) |
| Waveform widget | Reads the same queue |
| During scan | Dome runs a rotating cyan sweep; the green light blinks at 2 Hz while uploading |
| Scan result | Green flash on success, red flash on failure |

---

## 8. Web-app parity checklist

The checklist was built from the screenshots and your feature list. The live site could not be reached from this environment.

| Web app feature | Device implementation |
|---|---|
| National Index 1–1025, paged spreads ("1–24 / 1025", "Spread 1/43") | INDEX grid: 6 per page, 171 pages; header shows range / 1025 |
| Search by name, #, type, gen | Keypad jump (#), T9 name search, Type/Gen filters in MENU |
| TYPE / GEN / SORT dropdowns | MENU lists; sort by No./Name/Height/Weight/BST |
| RANDOM button | Hold the large A button |
| SOUND ON/OFF | MENU → Sound. Long-press the red indicator button to mute |
| Type colour squares on tiles | Same 10 px chips |
| "Hover for quick look" | Selected tile shows a quick-look strip on the OLED (name, types, BST) |
| "B INDEX · A RANDOM" hint bar | Same hint bar along the bottom of the screen |
| AI scan, TTS readout, entry #, species, types, height/weight, stats, evolution, abilities, moves, Registered/Caught | Covered in §6–§7 |
| SIGN IN / votes ("VOTES OFFLINE") | ❓ See open items |

---

## 9. Open items for your review

1. ❓ **Web-app sync.** Should the device sync its Registered set (and votes?) with `registered-to-pokedex.web.app`? If the app uses Firebase Auth/Firestore, I can add a device-link flow in Stage 5. I would need the app's Firebase project config and data model.
2. 🔶 **Display module.** Please confirm the exact Amazon listing you buy. I'll caliper-check its PCB outline, header position and whether it has a 3.3 V regulator-bypass jumper before Stage 2 freezes `PCB_DIMENSIONS.json`.
3. 🔶 **Body thickness of 30 mm.** This is driven by AA cells under the mainboard. AAA would give about 26 mm at ≈ 45 % of the runtime.
4. 🔶 **TCA8418 lifecycle.** It is still stocked at LCSC, but one listing marks it NRND. Keep it, with a fallback footprint, or move the cover keys to a second TCA9555 at 0x21?
5. **Tooling for Stages 2–4.** The EasyEDA Pro, Onshape and Bambu Lab MCP servers are **not connected** in this session. Stage 2 (schematic/PCB), Stage 3 (FeatureScript) and Stage 4 (`.3mf` plates) need them connected, or I can produce importable source files instead: EasyEDA-compatible netlist/JSON, FeatureScript text, and STL/3MF generated locally.
