# Master Bill of Materials (Stage 6, rev A)

| | |
|---|---|
| **Date** | 2026-11-30. Prices are single-build estimates in USD and move often, so recheck at order time |
| **Budget rule** | **≤ $100 for all components, including parts JLCPCB solders on, plus the pack prices you actually pay.** Excluded: PCB fabrication, JLC assembly fees (setup, stencil, extended-part loading), 3D-printing filament, shipping and tax |
| **Matches** | [`PROJECT_SPEC.md`](PROJECT_SPEC.md) rev A. Reference designators are preliminary until the Stage 2 schematic |

## Budget summary

| Section | Source | Subtotal |
|---|---|---|
| A. Mainboard components (JLC PCBA) | JLCPCB / LCSC | $15.46 |
| B. Cover daughterboard components (JLC PCBA) | JLCPCB / LCSC | $2.11 |
| C. Off-board electronics and consumables | Amazon | $28.00 |
| D. Modules and optics | AliExpress | $11.60 |
| E. Mechanical hardware | McMaster-Carr | $41.40 |
| **Total (counted)** | | **≈ $98.57** |

The headroom is thin, about $1.40, so the [budget levers](#budget-levers) table lists ways to save $7–$26 if prices rise.

**Link conventions:** `C…` links go to the LCSC product page. Where I have not verified the exact LCSC number, the link is an LCSC search on the manufacturer part number (MPN). McMaster part numbers marked "verify" were confirmed to exist in catalogue search results, but their price is an estimate.

---

## A. Mainboard — JLCPCB PCBA (SMD on rear side) + THT parts

| # | Ref | Part / MPN | LCSC | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-S3-WROOM-1-**N16R8** | [C2913202](https://www.lcsc.com/product-detail/C2913202.html) | 1 | 4.80 | 4.80 | Must be N16R8 (PCB antenna, octal PSRAM). Do not substitute the **1U** (u.FL) variant |
| 2 | U2, U3 | TI **TPS63060DSCR** buck-boost, 2.5–12 V in | [C48567](https://www.lcsc.com/product-image/C48567.html) | 2 | 1.75 | 3.50 | 3.3 V always-on and 5 V switched rails |
| 3 | L1, L2 | 1.5 µH, ≥ 3 A Isat, shielded 4×4 mm | [search](https://www.lcsc.com/search?q=1.5uH%204x4%20shielded%20power%20inductor) | 2 | 0.20 | 0.40 | Stage 2 picks the exact part from the JLC basic/preferred list |
| 4 | U4 | Maxim **MAX98357AETE+T** I²S Class-D | [C910544](https://www.lcsc.com/product-detail/C910544.html) | 1 | 1.40 | 1.40 | Mono, 3.2 W @ 4 Ω max. Capped at about 1 W in firmware |
| 5 | U5 | TI **TCA9555PWR** 16-bit I²C expander | [C465732](https://www.lcsc.com/product-detail/C465732.html) | 1 | 0.60 | 0.60 | 0x20. Left buttons and rail control |
| 6 | U6 | TI **DRV5032FBDBZR** Hall switch, omnipolar, 5 Hz | [C2655033](https://lcsc.com/product-detail/Hall-Switches_Texas-Instruments-DRV5032FBDBZR_C2655033.html) | 1 | 0.75 | 0.75 | Lid open/close, ≈ 0.5 µA |
| 7 | U7 | TI **SN74AHCT1G125DBVR** level shifter | [search](https://www.lcsc.com/search?q=SN74AHCT1G125DBVR) | 1 | 0.15 | 0.15 | 3.3 → 5 V LED data |
| 8 | U8 | Torex **XC6206P282MR** 2.8 V LDO | [search](https://www.lcsc.com/search?q=XC6206P282MR) | 1 | 0.08 | 0.08 | Camera AVDD |
| 9 | U9 | Torex **XC6206P122MR** 1.2 V LDO | [search](https://www.lcsc.com/search?q=XC6206P122MR) | 1 | 0.08 | 0.08 | Camera DVDD. Use a 1.5 V part instead for OV5640 |
| 10 | U10 | ST **USBLC6-2SC6** USB ESD | [C7519](https://www.lcsc.com/product-detail/C7519.html) | 1 | 0.10 | 0.10 | |
| 11 | Q1, Q2 | **AO3401A** P-MOSFET, −30 V | [C15127](https://www.lcsc.com/product-detail/C15127.html) | 2 | 0.04 | 0.08 | Q1 reverse polarity + USB back-feed block; Q2 3V3_SW load switch |
| 12 | D1 | **B5819W** Schottky, SOD-123 | [search](https://www.lcsc.com/search?q=B5819W) | 1 | 0.03 | 0.03 | VBUS → VIN_SYS isolation |
| 13 | F1 | PTC resettable fuse, 0.5 A hold, 1206 | [search](https://www.lcsc.com/search?q=PTC%201206%20500mA) | 1 | 0.05 | 0.05 | VBUS |
| 14 | J1 | USB-C 16-pin, **TYPE-C-31-M-12** | [C165948](https://www.lcsc.com/product-detail/C165948.html) | 1 | 0.20 | 0.20 | Data only. CC1/CC2 have 5.1 kΩ resistors to GND |
| 15 | J2 | microSD push-push socket, **TF-PUSH** | [C91145](https://www.lcsc.com/product-detail/C91145.html) | 1 | 0.20 | 0.20 | Card-detect switch to TCA9555 |
| 16 | J3 | FPC connector, 24-pin 0.5 mm, bottom contact | [search](https://www.lcsc.com/search?q=FPC%2024P%200.5mm%20bottom%20contact) | 1 | 0.15 | 0.15 | OV2640 flex |
| 17 | J4 | JST **SM08B-SRSS-TB** (SH 1.0 mm, 8-pin) | [search](https://www.lcsc.com/search?q=SM08B-SRSS-TB) | 1 | 0.15 | 0.15 | Hinge harness |
| 18 | J5, J6 | JST **S2B-PH-K-S** (PH 2.0 mm, 2-pin) | [search](https://www.lcsc.com/search?q=S2B-PH-K-S) | 2 | 0.05 | 0.10 | Battery leads, speaker |
| 19 | J7 | 1×14 2.54 mm low-profile machined socket strip | [search](https://www.lcsc.com/search?q=2.54mm%201x14%20female%20header%20low%20profile) | 1 | 0.30 | 0.30 | TFT module. 🔶 Count and height confirmed in Stage 2 |
| 20 | J8 | 1×4 2.54 mm female header | [search](https://www.lcsc.com/search?q=2.54mm%201x4%20female%20header) | 1 | 0.05 | 0.05 | OLED module |
| 21 | SW1 | Slide switch SPDT, **MSK-12C02** | [search](https://www.lcsc.com/search?q=MSK-12C02) | 1 | 0.10 | 0.10 | Drives regulator EN pins only |
| 22 | SW2–SW9 | Tactile switch 6×6×7 mm **THT** | [search](https://www.lcsc.com/search?q=tactile%20switch%206x6x7%20THT) | 8 | 0.03 | 0.24 | D-pad ×4, A, Voice, Reg, Menu. Front side: hand-solder or JLC THT |
| 23 | SW10 | Tactile switch, SMD 5.1 mm, **TS-1187A-B-A-B** | [C318884](https://www.lcsc.com/product-detail/C318884.html) | 1 | 0.03 | 0.03 | BOOT (GPIO0) recovery, internal |
| 24 | LED1–8 | **SK6812MINI-E** reverse-mount RGB | [C5149201](https://www.lcsc.com/product-detail/C5149201.html) | 8 | 0.09 | 0.72 | Needs a PCB cut-out per LED ([how reverse mounting works](https://www.adafruit.com/products/4960)). **Not** the MINI-EA (C5378731) |
| 25 | C1 | 220 µF 10 V polymer/tantalum bulk capacitor | [search](https://www.lcsc.com/search?q=220uF%2010V%20polymer%20tantalum) | 1 | 0.20 | 0.20 | Absorbs Wi-Fi TX bursts on VIN_SYS |
| 26 | — | Passives: about 70 R/C in 0402/0603/0805, including 22 µF converter output capacitors | JLC basic parts | lot | — | 1.00 | No per-part loading fee for basic parts |
| | | | | | **Subtotal A** | **15.46** | |

## B. Cover daughterboard — JLCPCB PCBA (SMD on outer side) + THT parts

| # | Ref | Part / MPN | LCSC | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|---|
| 27 | U11 | TI **TCA8418RTWR** keypad scanner | [C138713](https://www.lcsc.com/product-image/C138713.html) | 1 | 1.10 | 1.10 | 0x34. One listing marks it NRND, so a fallback footprint will be added |
| 28 | SW11–SW24 | Tactile switch 6×6×7 mm **THT** | [search](https://www.lcsc.com/search?q=tactile%20switch%206x6x7%20THT) | 14 | 0.03 | 0.42 | 0–9, 2 white, 2 dark |
| 29 | LED9 | **SK6812MINI-E** (shines through the PCB to the inner face) | [C5149201](https://www.lcsc.com/product-detail/C5149201.html) | 1 | 0.09 | 0.09 | Yellow indicator (colour set in firmware) |
| 30 | LED10–12 | **WS2812B-2020** top-emitting RGB | [search](https://www.lcsc.com/search?q=WS2812B-2020) | 3 | 0.10 | 0.30 | Exterior LED strip, faces outward |
| 31 | — | Passives (I²C, INT, LED decoupling) | JLC basic | lot | — | 0.20 | |
| | | | | | **Subtotal B** | **2.11** | |

## C. Amazon

| # | Item | Spec to search / buy | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|
| 32 | 3.5″ IPS TFT module | **480×320, SPI, ST7796S/ST7796U driver, 14-pin 2.54 mm header** (search: [Amazon "3.5 inch IPS ST7796 SPI 480x320"](https://www.amazon.com/s?k=3.5+inch+IPS+ST7796+SPI+480x320)). Comparable non-Amazon units: [Elecrow ST7796 3.5″ IPS](https://www.elecrow.com/3-5-ips-spi-lcd-capacitive-touch-module-st7796-driver-320-480-resolution.html), [Waveshare 3.5″ capacitive](https://www.waveshare.com/3.5inch-Capacitive-Touch-LCD.htm) | 1 | 17.00 | 17.00 | A touch version is fine; touch is not wired. **Send me the exact listing** so `PCB_DIMENSIONS.json` matches it |
| 33 | AA alkaline batteries | 8-pack, any brand ([search](https://www.amazon.com/s?k=AA+alkaline+batteries+8+pack)) | 1 | 5.50 | 5.50 | 4 in use + 4 spare |
| 34 | microSD card | 16 GB, A1 / Class 10 ([search](https://www.amazon.com/s?k=16GB+microSD+A1)) | 1 | 5.50 | 5.50 | Content is about 400 MB, so any size from 4 GB up works |
| | | | | **Subtotal C** | **28.00** | |

## D. AliExpress

| # | Item | Spec to search / buy | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|
| 35 | Camera module | **OV2640**, 24-pin 0.5 mm FPC, **40 mm flex**, 66° FOV ([search](https://www.aliexpress.us/w/wholesale-OV2640-24pin-40mm.html)) | 1 | 4.00 | 4.00 | Pin-out must match the ESP32-CAM 24-pin standard. OV5640 (≈ $9) is the upgrade path |
| 36 | OLED | **0.91″ 128×32 SSD1306 I²C**, white, 4-pin ([search](https://www.aliexpress.us/w/wholesale-0.91-oled-128x32-i2c.html)) | 1 | 1.70 | 1.70 | Sits behind the green filter window |
| 37 | Speaker | 8 Ω 1 W, **28 mm round, ≤ 5 mm thick** ([search](https://www.aliexpress.us/w/wholesale-8ohm-1w-28mm-speaker.html)) | 1 | 1.60 | 1.60 | Moved from Amazon (about $6.50 for a pack there) to stay under budget |
| 38 | Dome lens | 30 mm clear acrylic hemisphere / cabochon ([search](https://www.aliexpress.us/w/wholesale-30mm-clear-acrylic-dome.html)) | 1 pk | 1.80 | 1.80 | Optional. Sits over the printed translucent-cyan diffuser |
| 39 | Hinge harness | **JST-SH 1.0 mm 8-pin, single-ended, pre-crimped, 200 mm, silicone 28–30 AWG** ([search](https://www.aliexpress.us/w/wholesale-JST-SH-1.0-8pin-silicone-cable.html)) | 1 pk | 2.50 | 2.50 | The cut end goes through the tube and is soldered to the cover pads |
| | | | | **Subtotal D** | **11.60** | |

The LEDs and tactile switches are on the LCSC lists rather than AliExpress because JLC solders them during assembly. If you hand-build, AliExpress 6×6 tactile switches and WS2812B-2020 strips are direct equivalents.

## E. McMaster-Carr

| # | Item | McMaster P/N | Qty | Unit $ (est.) | Ext $ | Notes |
|---|---|---|---|---|---|---|
| 40 | Hinge tube, 304 stainless seamless, **1/4″ OD × 0.035″ wall (0.18″ ID)**, 1 ft | [9773T13](https://www.mcmaster.com/9773T13/) (verify) | 1 | 9.00 | 9.00 | Cut to about 120 mm with a tube cutter and deburr the bore |
| 41 | Brass tapered heat-set inserts, **M2.5 × 0.45**, 5.6 mm installed length, pack of 100 | [94180A323](https://www.mcmaster.com/94180A323/) (verify) | 1 pk | 14.00 | 14.00 | About 24 used: PCBs, shells, battery door |
| 42 | Socket head screws, 18-8 stainless, **M2.5 × 0.45 × 6 mm**, pack of 100 | [91292A series, M2.5 filter](https://mcmaster.com/products/screws/thread-size~m2-5) (choose 6 mm) | 1 pk | 6.00 | 6.00 | |
| 43 | Neodymium disc magnet, **1/4″ OD × 1/4″, N45, magnetized through thickness** | [5862K116](https://www.mcmaster.com/product/5862K116/) | 3 | 1.80 | 5.40 | 2 for the latch pair, 1 to trigger the lid-sense Hall IC |
| 44 | AA battery contacts, nickel-plated steel: 1 × button, 1 × spring, 3 × two-cell bridge | [2419N34](https://www.mcmaster.com/2419N34/) + [2419N35](https://www.mcmaster.com/2419N35/) + [2419N36](https://www.mcmaster.com/2419N36/) (bridge, pack of 10) — [catalogue](https://www.mcmaster.com/products/battery-contacts) | 1 set | 7.00 | 7.00 | 🔶 Check that each bridge pairs a spring with a flat button (series + to −). If 2419N36 turns out to be flat-to-flat, use the spring/button bridge on the same page |
| | | | | **Subtotal E** | **41.40** | |

---

## Not counted in the $100 (for awareness)

| Item | Estimate | Notes |
|---|---|---|
| JLCPCB fabrication: mainboard 4-layer ≈ 110 × 158 mm and cover 2-layer ≈ 104 × 112 mm, 5 pcs each | Varies by options | Excluded per brief |
| JLC PCBA setup, stencil, THT soldering | Varies | Excluded |
| Extended-part loading fees | ≈ $3 per unique extended part, about 15 parts | Excluded. "Preferred extended" parts waive the fee, and Stage 2 will favour them |
| Filament (Bambu): red, matte black, silver silk, translucent cyan/red/yellow/green/blue | — | Excluded |
| Tools: soldering iron with heat-set tip ([92160A315 tip set](https://www.mcmaster.com/products/heat-set-insert-tips), optional), multimeter, tube cutter, Kapton tape | — | Assumed on hand |
| Shipping, tax, duties | — | Excluded |

## Budget levers

Each lever below brings the total down from the ≈ $98.57 baseline.

| Lever | Saves | Trade-off |
|---|---|---|
| Buy the TFT on AliExpress (≈ $10) instead of Amazon | ≈ $7 | 2–3 week shipping |
| Buy M2.5 inserts as an Amazon/AliExpress kit (≈ $6) instead of McMaster | ≈ $8 | Looser dimensional tolerance |
| Print the dome instead of buying acrylic | $1.80 | Slightly less glossy lens |
| Use AA cells and a microSD card you already own | $11.00 | — |
| Drop the 3 exterior-strip LEDs | $0.30 + 3 loading fees | Loses the "LED strip when closed" feature |

## Part-choice rationale and rejected options

| Rejected | Why |
|---|---|
| ESP32-S3 dev board from Amazon | Adds ≈ 8 mm of thickness and $8–12, and duplicates the USB, regulator and buttons already designed into the mainboard. The WROOM module is soldered on by JLC instead |
| TPS63020 / TPS63802 buck-boost | Input maximum is 5.5 V, but fresh 4 × AA reach 6.4 V |
| Slide switch in series with the battery | Mini slide switches are rated ≈ 0.3 A, below our ≈ 1 A worst-case peak, so SW1 switches the EN pins instead |
| Plain Schottky diode for reverse polarity | Drops 0.3–0.4 V, which is 6–10 % of the energy of a depleted pack. The P-FET plus VBUS-gated gate costs nothing extra |
| MCP23017 | Same role as the TCA9555, but slightly costlier and with the same pin count |
| FFC ribbon through the hinge | 6–8 mm wide flat cable cannot pass through a round 4.6 mm bore. Round silicone wire only twists |
