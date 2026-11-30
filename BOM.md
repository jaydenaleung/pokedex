# Master Bill of Materials (Stage 6, rev B)

| | |
|---|---|
| **Date** | 2026-11-30. Prices are single-build USD estimates; recheck at order time |
| **Budget rule** | **≤ $100 for all components**, including the parts JLC solders on, at the pack prices you actually pay. PCB fabrication, PCBA fees and filament are listed separately below |
| **Matches** | [`PROJECT_SPEC.md`](PROJECT_SPEC.md) rev B. Reference designators are preliminary until the Stage 2 schematic |

### Changes from rev A

| Removed | Added |
|---|---|
| OV2640 camera, camera LDOs, FPC connector | — |
| TCA9555, level shifter, 12 addressable LEDs → discrete LEDs | — |
| Slide switch, OLED module | — |
| Speaker on wires → JLC-assembled SMD speaker | — |
| McMaster battery contacts → PCB-mount 4×AA holder | — |
| Heat-set inserts → thread-forming screws | — |
| 3.5″ module → 2.8″ 4:3 IPS bare panel on ZIF | — |
| — | 2 × 2N7002 |
| — | 1 reverse-mount LED (cover exterior dot) |

## Budget summary

| Section | Source | Subtotal |
|---|---|---|
| A. Mainboard components (JLC PCBA) | JLCPCB / LCSC (+ JLC global sourcing for the holder) | $16.86 |
| B. Cover board components (JLC PCBA) | JLCPCB / LCSC | $0.75 |
| C. Consumables | Amazon | $11.00 |
| D. Display, harness, optics | AliExpress | $9.30 |
| E. Mechanical hardware | McMaster-Carr | $21.50 |
| **Total** | | **≈ $59.41** (≈ $41 headroom) |

---

## A. Mainboard — single-sided SMD (front), plus one THT part on the rear

| # | Ref | Part / MPN | Link | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-S3-WROOM-1-**N16R8** | [C2913202](https://www.lcsc.com/product-detail/C2913202.html) | 1 | 4.80 | 4.80 | PCB-antenna version. **Not** 1U |
| 2 | U2, U3 | TI **TPS63060DSCR** buck-boost | [C48567](https://www.lcsc.com/product-image/C48567.html) | 2 | 1.75 | 3.50 | Same MPN for both rails, so one loading fee |
| 3 | L1, L2 | 1.5 µH, ≥ 3 A Isat, shielded 4×4 mm | [search](https://www.lcsc.com/search?q=1.5uH%204x4%20shielded%20power%20inductor) | 2 | 0.20 | 0.40 | Stage 2 picks a basic/preferred part |
| 4 | U4 | **MAX98357AETE+T** I²S amplifier | [C910544](https://www.lcsc.com/product-detail/C910544.html) | 1 | 1.40 | 1.40 | |
| 5 | U5 | TI **TCA8418RTWR** keypad scanner | [C138713](https://www.lcsc.com/product-image/C138713.html) | 1 | 1.10 | 1.10 | All 22 keys. 🔶 NRND note |
| 6 | U6 | TI **DRV5032FBDBZR** Hall switch | [C2655033](https://lcsc.com/product-detail/Hall-Switches_Texas-Instruments-DRV5032FBDBZR_C2655033.html) | 1 | 0.75 | 0.75 | Lid open/close |
| 7 | U7 | **USBLC6-2SC6** USB ESD protection | [C7519](https://www.lcsc.com/product-detail/C7519.html) | 1 | 0.10 | 0.10 | |
| 8 | Q1, Q2 | **AO3401A** P-MOSFET | [C15127](https://www.lcsc.com/product-detail/C15127.html) | 2 | 0.04 | 0.08 | Reverse polarity / 3V3_SW switch |
| 9 | Q3, Q4 | **2N7002** N-MOSFET | [C8545](https://www.lcsc.com/product-detail/C8545.html) | 2 | 0.02 | 0.04 | Backlight PWM, dome PWM |
| 10 | D1 | **B5819W** Schottky | [search](https://www.lcsc.com/search?q=B5819W) | 1 | 0.03 | 0.03 | VBUS isolation |
| 11 | F1 | PTC fuse, 0.5 A hold, 1206 | [search](https://www.lcsc.com/search?q=PTC%201206%20500mA) | 1 | 0.05 | 0.05 | |
| 12 | J1 | USB-C 16-pin **TYPE-C-31-M-12** | [C165948](https://www.lcsc.com/product-detail/C165948.html) | 1 | 0.20 | 0.20 | Data only |
| 13 | J2 | microSD push-push **TF-PUSH** | [C91145](https://www.lcsc.com/product-detail/C91145.html) | 1 | 0.20 | 0.20 | |
| 14 | J3 | FPC ZIF connector; pitch and pin count match the chosen panel (typically 18-pin) | [search](https://www.lcsc.com/search?q=FPC%20connector%2018P%20flip%20lock) | 1 | 0.20 | 0.20 | TFT flex |
| 15 | J4 | JST **SM10B-SRSS-TB** (SH 1.0 mm, 10-pin) | [search](https://www.lcsc.com/search?q=SM10B-SRSS-TB) | 1 | 0.15 | 0.15 | Hinge harness. Same MPN as #23 |
| 16 | LS1 | SMD micro-speaker, 8 Ω, ≈ 15 × 11 to 20 × 15 mm, ≤ 4 mm tall | [search](https://www.lcsc.com/search?q=SMD%20speaker%208ohm) | 1 | 0.60 | 0.60 | Sits under the bezel grille. 🔶 Part fixed in Stage 2 |
| 17 | SW1–SW9 | Tactile SMD 5.1 × 5.1 × 1.5 mm, **TS-1187A-B-A-B** | [C318884](https://www.lcsc.com/product-detail/C318884.html) | 9 | 0.03 | 0.27 | D-pad ×4, A, Voice, Reg, Menu, + BOOT. Same MPN as #22 |
| 18 | D1–D9 | 0603 LEDs: blue ×2, red ×3, yellow ×1, green ×3 | JLC basic | 9 | 0.01 | 0.09 | Dome, R/Y/G, red dots, green window |
| 19 | BT1 | **Keystone 2477**, 4 × AA holder, PC pins, 16 mm tall | [Digi-Key](https://www.digikey.com/en/products/detail/keystone-electronics/2477/303822) | 1 | 1.90 | 1.90 | Soldered by JLC through global sourcing. Alternative: MPD [BA4AAPC](https://www.digikey.com/en/products/detail/mpd-memory-protection-devices/BA4AAPC/2439225). Fallback: you solder 2 pins |
| 20 | C1 | 220 µF 10 V polymer/tantalum | [search](https://www.lcsc.com/search?q=220uF%2010V%20polymer%20tantalum) | 1 | 0.20 | 0.20 | VIN_SYS bulk |
| 21 | — | Passives: about 60 R/C, plus 22 Ω 0805 backlight resistor | JLC basic | lot | — | 0.80 | |
| | | | | | **Subtotal A** | **16.86** | |

## B. Cover board — passive, single-sided SMD (inner face)

| # | Ref | Part / MPN | Link | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|---|
| 22 | SW10–SW23 | **TS-1187A-B-A-B** | [C318884](https://www.lcsc.com/product-detail/C318884.html) | 14 | 0.03 | 0.42 | 0–9, 2 white, 2 dark |
| 23 | J5 | JST **SM10B-SRSS-TB** | [search](https://www.lcsc.com/search?q=SM10B-SRSS-TB) | 1 | 0.15 | 0.15 | |
| 24 | D10 | 0603 yellow LED | JLC basic | 1 | 0.01 | 0.01 | Inner yellow light |
| 25 | D11 | 1206 **reverse-mount** yellow LED, e.g. Kingbright APTR3216SYCK | [search](https://www.lcsc.com/search?q=reverse%20mount%20LED%201206%20yellow) | 1 | 0.15 | 0.15 | Exterior dot, shines through a PCB hole |
| 26 | — | 2 LED resistors | JLC basic | 2 | 0.01 | 0.02 | |
| | | | | | **Subtotal B** | **0.75** | |

## C. Amazon

| # | Item | Spec | Qty | Unit $ | Ext $ |
|---|---|---|---|---|---|
| 27 | AA alkaline batteries | 8-pack, any brand ([search](https://www.amazon.com/s?k=AA+alkaline+batteries+8+pack)) | 1 | 5.50 | 5.50 |
| 28 | microSD card | 4–16 GB, A1 ([search](https://www.amazon.com/s?k=16GB+microSD+A1)) | 1 | 5.50 | 5.50 |
| | | | | **Subtotal C** | **11.00** |

## D. AliExpress

| # | Item | Spec | Qty | Unit $ | Ext $ | Notes |
|---|---|---|---|---|---|---|
| 29 | **2.8″ IPS TFT bare panel** | 240 × 320, **ST7789V**, 4-wire SPI, FPC tail (typically 18-pin), parallel LED backlight ([search](https://www.aliexpress.us/w/wholesale-2.8-inch-IPS-ST7789-240x320-SPI-18pin.html)) | 1 | 5.00 | 5.00 | 🔶 Stage 2 locks one exact listing with a datasheet. Candidate on LCSC: [C5329584](https://www.lcsc.com/product-detail/C5329584.html) (verify 2.8″) |
| 30 | Pre-crimped harness leads | **JST-SH 1.0 mm**, loose pre-crimped silicone leads, 150–200 mm, + 2 × 10-pin housings ([search](https://www.aliexpress.us/w/wholesale-JST-SH-1.0-pre-crimped-wire.html)) | 1 pk | 2.50 | 2.50 | Contacts pass through the 4.57 mm tube bore; housings are clicked on afterwards |
| 31 | Dome lens | 25–30 mm clear acrylic hemisphere ([search](https://www.aliexpress.us/w/wholesale-25mm-clear-acrylic-dome.html)) | 1 pk | 1.80 | 1.80 | Optional; the printed translucent lens works without it |
| | | | | **Subtotal D** | **9.30** | |

## E. McMaster-Carr

| # | Item | P/N | Qty | Unit $ (est.) | Ext $ | Notes |
|---|---|---|---|---|---|---|
| 32 | 304 stainless seamless tube, 1/4″ OD × 0.035″ wall (0.18″ ID), 1 ft | [9773T13](https://www.mcmaster.com/9773T13/) (verify) | 1 | 9.00 | 9.00 | Cut to 104 mm |
| 33 | Neodymium disc magnet, **1/4″ OD × 1/8″, N42+, magnetized through thickness** | [5862K series](https://www.mcmaster.com/products/magnets/grade~n45) (pick the through-thickness row; 5862K203 is through-*diameter*, so avoid it) | 3 | 1.50 | 4.50 | Latch pair + Hall sense magnet. Thin enough for the 7.5 mm cover |
| 34 | Thread-forming screws for plastic, 18-8 stainless, **M2.5 × 7 mm**, pan head | [99461A654](https://www.mcmaster.com/product/99461A654/) | 1 pk | 8.00 | 8.00 | Driven straight into printed bosses. No inserts |
| | | | | | **Subtotal E** | **21.50** | |

---

## JLC PCB + PCBA estimate (outside the $100, but kept tight)

This assumes **one panelized 2-layer order** (mainboard + cover in one panel), Economic PCBA, and **2 assembled panels** (JLC's minimum).

| Line | Estimate | How it's kept low |
|---|---|---|
| PCB fabrication, 2-layer 1.6 mm, ≈ 180 × 132 mm panel, 5 pcs | ≈ $10–20 | 2-layer is enough now that the camera's DVP bus is gone |
| PCBA setup + stencil | ≈ $10 | Paid **once** because both boards share one panel |
| Extended-part loading, about 10 parts × $3 | ≈ $30 | Shared MPNs for both converters, all 23 switches and both JST connectors; everything else is a basic part |
| Components for the 2nd unit | ≈ $17.60 | You get a spare set of boards |
| Battery holder (global sourcing + THT soldering) | ≈ $5–10 | Or skip it and solder 2 pins yourself |
| Shipping | ≈ $15–25 | |
| **Rough total** | **≈ $90–115 for 2 complete board sets** | A firm quote comes after Stage 2 BOM/CPL export |

Filament is excluded: Pokédex red, matte black, light grey (bezel), silver silk, and translucent blue/red/yellow/green.

## Budget levers (if needed)

| Lever | Saves |
|---|---|
| Use AA cells and a microSD card you already own | $11.00 |
| Skip the acrylic dome (printed lens only) | $1.80 |
| Drop the exterior dot LED (D11) | $0.15 + one $3 loading fee |
| Solder the battery holder yourself | ≈ $5–10 PCBA |

## Upgrade options (not in the total)

| Option | Adds | Notes |
|---|---|---|
| 0.96″ 128 × 64 SSD1306 OLED behind the green window | ≈ $2 + one SMD header | Live status line |
| Real display in the cover's black panel (2.42″ SSD1309 I²C) | ≈ $9 + 3 harness wires | Shows the keypad entry / stats |
