# Stage 2 part selection — findings (2026-11-30)

Sources: the EasyEDA Pro system library (`lib_Device.getByLcscIds`, which returns the **JLCPCB Part Class**) and the JLCPCB parts search API (`selectSmtComponentList/v2`: `componentLibraryType: "base"` for Basic, `preferredComponentFlag: true` for Preferred Extended), queried 2026-11-30. Lookup script: `hardware/eda_scripts/lib_lookup.js`.

## Confirmed as specified

| Ref | Part | LCSC | Class | JLC price (1+) | Notes |
|---|---|---|---|---|---|
| U1 | ESP32-S3-WROOM-1-N16 | C2913199 | Extended | $4.92 | 870 in stock |
| J2/J3/J4 | AFC07-S18FCC-00 18P 0.5 mm ZIF, bottom contact | C11054 | Extended | $0.075 | 14 668 in stock |
| J1 | USB-TYPE-C-019 16P | C2927039 | Extended | — | No Basic or Preferred USB-C exists |
| SW | TS-1187A-B-A-B 5.1 × 5.1 mm | C318884 | **Basic** | | |
| Q (N) | AO3400A | C20917 | **Basic** | | |
| Q (P) | AO3401A | C15127 | **Basic** | | |
| Q | 2N7002 | C8545 | **Basic** | | |
| D1 | **SS14** (SMA) | C2480 | **Basic** | $0.019 | ✅ open item closed. B5819W (C64885) is only Preferred Extended |
| R/C | 0603 1 %, 0603/0805 MLCC | C25804, C25803, C22935, C23178, C23186, C21190, C22775, C22961, C14663, C15849, C19702, C45783 | **Basic** | | |

## Problems found

### P1 — TLV62569 cannot take 4 × AA (⚠ D5: contradicts a §A decision)
The library and TI datasheet give **VIN 2.5–5.5 V** (abs. max 6 V). Four fresh alkalines are 6.0–6.4 V open-circuit, and the device sits open-circuit in deep sleep. Candidates with 100 % duty mode and 3–17 V input (both Extended, so the Extended count does not change):

| Part | LCSC | JLC $ | Iq | Package | Output |
|---|---|---|---|---|---|
| **TPS629210DRLR** | C5219301 | 0.50 | **4 µA** | SOT-583 (leaded) | adjustable (FB divider) |
| TPS62162DSGR | C40256 | 1.14 | 17 µA | WSON-8 2 × 2 + EP | fixed 3.3 V |

### P2 — No Basic or Preferred 2.2 µH power inductor exists (⚠ D5: +1 Extended part)
JLC's Basic library has only two inductors (10 µH multilayer chips). No Preferred-Extended power inductor matches. Best Extended part: **SMNR4020-2.2UH** (C135262, 4 × 4 × 2 mm, 3.4 A, 46 mΩ, $0.053, 116 k in stock). This is the contingency fee the BOM already carried: +$3.07 (+35 % duty).

### P3 — LEDs (no gate: all Basic)
JLC has exactly six Basic LEDs: red 0603 (C2286), white 0603 (C2290), yellow 0805 (C2296), green 0805 (C2297), white 0805 (C34499) and red 0805 (C84256). **There is no Basic blue LED.**
→ The dome uses **white C2290 behind the translucent-blue dome**, and the cover's yellow light uses yellow 0805 C2296. Green window and G light: C2297. Red R light and dots: C2286. The yellow Y light: C2296.

### P4 — Display panel (⚠ needs a decision)
No 2.8″ ST7789 panel with an **18-pin** 0.5 mm FPC *and* a published pin table was found. The only 2.8″ IPS ST7789 panel with a readable datasheet is:

**Tailor Pixels TTH028BVS-01**: 2.8″ IPS, 240 × 320, ST7789V2, 4-wire SPI, outline 50.0 × 69.2 × 2.4 mm, active area 43.2 × 57.6 mm, 500 cd/m², **16-pin** FPC:

| Pin | 1–2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15–16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Signal | LEDK | NC | VCC | NC | RESET | CS | SCK | DC (LSA0) | SDA | TE | GND | IOVCC | NC | LEDA |

The backlight is parallel LEDs at 15–20 mA each; the datasheet gives no Vf. The FPC pitch is only on the drawing, which could not be rendered here (expected 0.5 mm; confirm with the seller).

If chosen, both ZIFs and the hinge FFC become **16-pin** (AFC07-S16FCC-00, C11053, $0.097, still one Extended fee per board). The hinge needs 12 signals, leaving 4 spare.

### P4 resolved — TTH028BVS-01 confirmed (research, 2026-11-30)

Source: Tailor Pixels datasheet V2 (2023-06-08), mechanical drawing p.5, pin table p.6–7.

| Fact | Value |
|---|---|
| FPC | 16 pins, **0.50 mm pitch**, 0.25 mm fingers, tail 8.50 mm wide, contacts 3.0 mm long, **0.30 ± 0.03 mm** thick at the contacts (PI stiffener 0.2) — fits the 0.5 mm / 0.3 mm ZIF |
| Pin 1 | **right-hand side** when looking at the screen (front) with the tail pointing down; fingers on the front (viewing) side, stiffener on the back |
| Tail | exits the short (50 mm) edge, centred, 50 mm long from the module edge |
| Backlight | **4 white LEDs in parallel**, common anode, **Vf 3.2 V @ 20 mA each** (80 mA total); datasheet recommends 15–20 mA per LED, constant current |
| Supplies | VCC 2.4–3.3 V, IOVCC 1.65–3.3 V |
| Buying | Tailor Pixels inquiry form only (US$3.50–5.50). No AliExpress listing under this part number. The maithoga 2.8″ 16-pin ST7789T3 lookalike (AliExpress 3256808932959932) has the same outline but a **different pinout — not a drop-in** |

**Backlight change (autonomous, see GATES.md):** Vf 3.2 V fails the spec's ≤ 3.1 V rule for 3.3 V drive. The
backlight anode now comes from **VIN_SYS through R12 = 22 Ω 1206 (C17958, Basic, 0.25 W)**; the firmware scales
the PWM duty with the measured battery voltage so the average stays ≤ 70 mA (peak ≈ 32 mA per LED on fresh
cells). The spec's TPS61040 fallback would have added two Extended parts and broken the $100 budget.

### P5 — Display moved to LCSC: HS24CG003-ARX (rev C.4, 2026-12-01)

The user asked to buy only from known distributors. Every in-stock 320 × 240 colour panel on LCSC was checked
(category "LCD, OLED, Graphic", filter 320x240, pinout/footprint read from each part's EasyEDA data):

| LCSC | Part | Format | Verdict |
|---|---|---|---|
| **C5329583** | **HS24CG003-ARX** 2.4″ IPS ST7789T3, $4.06, 214 in stock | **Bare panel, 16-pin 1.0 mm FPC**, resistive touch (unused) | **Chosen** |
| C5329587 / C5329586 | HS24S010B 2.4″ / HS20S010B 2.0″ | Module board with 2.54 mm headers | Hand-soldered headers |
| C18198244 / C2939938 | HS28B02A / HS280S010B 2.8″ | 56 × 86 / 55 × 91 mm module boards with headers | Too big |
| C18198245 | HS28QI084RX 2.8″ ILI9341V | 16-bit parallel only | Not enough GPIOs |
| C5329584 | HS280S030RX 2.8″ ST7789 | Same active area as before | Out of stock |

Datasheet (LCSC PDF, text layer): outline 42.72 × 60.26 mm, active 36.72 × 48.96 mm, all-direction viewing,
4 white LEDs in parallel (Vf 2.8–3.2 V, 80 mA total max), pins 1 GND, 2 GND, 3–6 touch, 7 GND, 8 VCC, 9 SDI,
10 DC, 11 SCL, 12 CS, 13 RST, 14 FMARK (described as NC), 15 LED-K, 16 LED-A. Geometry from the EasyEDA footprint:
1.0 mm pitch, 17.9 mm tail from the short edge, contacts offset 4.4–21.4 mm from the panel's left edge (front view,
tail down; pin 1 on the right). **Thickness is not printed in the text layer: 3.9 mm assumed (with the touch layer).**
J2 = HDGC 1.0-B-16PWB (C2915496, Extended): double-sided contacts, so the face of the folded tail does not matter.
