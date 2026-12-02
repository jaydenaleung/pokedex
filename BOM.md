# Master Bill of Materials (Stage 6, rev C.4)

| | |
|---|---|
| **Date** | 2026-11-30. JLC prices are **live part-page prices** (1+ qty) read on jlcpcb.com after Stage 2; fees are JLC's published rates. Re-check in the cart before ordering (gate D1) |
| **Budget rule** | **≤ $100 all-in**: parts for the 2 boards JLCPCB must assemble per design, PCB fabrication, PCBA fees, 35 % US duty, shipping, and off-board parts. Excluded: filament and US state sales tax (0–≈ 10 %) |
| **Matches** | [`PROJECT_SPEC.md`](PROJECT_SPEC.md) rev C.4 and the generated `hardware/<board>/<board>_bom_jlc.csv` |

## Bottom line

| | Total |
|---|---|
| List price, no discounts | ≈ $123 |
| **After your coupons** (§5), batteries bought | **≈ $97–104** + sales tax |
| After coupons, with AA cells you already own (§6) | **≈ $92–99** |

Rev C.4: the display is now the LCSC HS24CG003-ARX (fixed price, ships with the JLC order), so there is no unknown shipping left. The range is the 35 % duty: JLC usually charges it on the amount you pay, which gives the low end. To stay under $100 in every case, use your own AA cells, or buy a cheaper magnet pack (§6).

The only soldering you do is **4 easy through-hole joints** (battery-holder and speaker leads). Everything SMD is soldered by JLCPCB.

---

## 1. JLCPCB cart: two batches, each Economic PCBA, 2 boards assembled per design

| Line | Batch A: Mainboard | Batch B: Cover board | Source |
|---|---|---|---|
| PCB, 2-layer, ≤ 100 × 100 mm, 5 pcs (order through the **JLCONE app** for the $2 promo) | 2.00 | 2.00 | [JLCONE promo](https://jlcpcb.com/help/article/jlcone-desktop-app) |
| PCBA setup | 8.18 | 8.18 | [JLC PCBA price](https://jlcpcb.com/help/article/pcb-assembly-price) |
| Stencil | 1.53 | 1.53 | [JLC prototype assembly](https://jlcpcb.com/solutions/pcb-prototype-assembly) |
| Extended-part loading at $3.07 each | 6 parts → 18.42 | 1 part → 3.07 | [JLC PCBA FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Solder joints at $0.0016 each (SMD pads × 2 boards) | 534 → 0.85 | 156 → 0.25 | Same |
| Components for 2 units (§2), plus ≈ 10 % attrition and minimum-order slack | 15.10 | 1.40 | §2 |
| **Goods** | **46.08** | **16.43** | |
| **SMT coupon** | **−10.00** ("SMT Membership $10", valid to 12/27) | **−9.00** ("PCBA Special Offer $9", valid to 12/30) | Your coupons |
| **Goods after coupons** | **36.08** | **7.43** | |

| Cart totals | $ |
|---|---|
| Goods after coupons, A + B | 43.51 |
| US duty at 35 %, pre-collected. $15.23 if charged on the value after coupons; $21.88 if on the value before | 15.23 – 21.88 |
| Shipping: both batches combined in one parcel, Global Standard Direct Line | ≈ 15.00 ([comparepcb](https://comparepcb.com/pcb-shipping-to-united-states)) |
| **JLCPCB total** | **≈ 73.74 – 80.39** |

**The 7 loading fees** (Extended parts, $3.07 each):
- Batch A: ESP32-S3-WROOM-1-N16, TPS629210DRLR buck, SMNR4020-2.2UH inductor, USB-C C165948, 16-pin 0.5 mm ZIF C19191130 (hinge, J3), 16-pin 1.0 mm FPC connector C2915496 (display, J2).
- Batch B: the 16-pin ZIF again.
- Everything else (switches, FETs, SS14, LEDs, all passives) is **Basic**: no fee.

## 2. Components per unit (JLC-assembled)

| # | Ref | Part | LCSC | JLC class | Qty main / cover | Unit $ | Ext $ (one unit) |
|---|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-S3-WROOM-1-**N16** | [C2913199](https://jlcpcb.com/partdetail/C2913199) | Ext | 1 / – | 4.92 | 4.92 |
| 2 | U2 | TI **TPS629210DRLR** 1 A sync buck, 3–17 V in, 4 µA Iq, 100 % duty | [C5219301](https://jlcpcb.com/partdetail/C5219301) | Ext | 1 / – | 0.50 | 0.50 |
| 3 | L1 | **SMNR4020-2.2UH**, 3.4 A, 46 mΩ | [C135262](https://jlcpcb.com/partdetail/C135262) | Ext | 1 / – | 0.053 | 0.05 |
| 4 | J1 | USB-C 16-pin receptacle TYPE-C-31-M-12 | [C165948](https://jlcpcb.com/partdetail/C165948) | Ext | 1 / – | 0.187 | 0.19 |
| 5 | J3 / J4 | FPC/FFC ZIF **16-pin** 0.5 mm, double-sided contacts (hinge) | [C19191130](https://jlcpcb.com/partdetail/C19191130) | Ext | 1 / 1 | 0.149 | 0.30 |
| 5a | J2 | FPC **16-pin 1.0 mm**, double-sided contacts, right angle, non-latching (display) | [C2915496](https://jlcpcb.com/partdetail/C2915496) | Ext | 1 / – | 0.13 | 0.13 |
| 6 | SW | Tactile switch TS-1187A-B-A-B | [C318884](https://jlcpcb.com/partdetail/C318884) | **Basic** | 10 / 14 | 0.02 | 0.48 |
| 7 | Q | **AO3400A** (H-bridge low side, dome) | [C20917](https://jlcpcb.com/partdetail/C20917) | **Basic** | 3 / – | 0.08 | 0.24 |
| 8 | Q | **AO3401A** (reverse polarity, 3V3_SW, H-bridge high side) | [C15127](https://jlcpcb.com/partdetail/C15127) | **Basic** | 4 / – | 0.04 | 0.16 |
| 9 | Q | **2N7002** (backlight) | [C8545](https://jlcpcb.com/partdetail/C8545) | **Basic** | 1 / – | 0.013 | 0.01 |
| 10 | D1 | **SS14** Schottky (VBUS) | [C2480](https://jlcpcb.com/partdetail/C2480) | **Basic** | 1 / – | 0.019 | 0.02 |
| 11 | LEDs | red 0603 C2286 ×3, white 0603 C2290 ×2, yellow 0805 C2296 ×1 / ×1, green 0805 C2297 ×3 | JLC Basic | **Basic** | 9 / 1 | 0.005 | 0.05 |
| 12 | R12 | 22 Ω 1206 backlight resistor | [C17958](https://jlcpcb.com/partdetail/C17958) | **Basic** | 1 / – | 0.003 | 0.00 |
| 13 | — | Other 0603 resistors and MLCCs | JLC Basic | **Basic** | 43 / 1 | ≈ 0.003 | 0.15 |
| | | | | | | **Per unit, main / cover** | **≈ 6.80 / 0.44** |

**Through-hole pads (no part, nothing for JLC to place):** `BAT+`/`BAT−` and `SPK+`/`SPK−`. Each is a 1.0 mm plated hole with a strain-relief slot beside it.

## 3. Off-board parts (sources are listing snapshots)

| # | Item | Spec | Est. $ | Source |
|---|---|---|---|---|
| 13 | 2.4″ IPS bare panel **HS HS24CG003-ARX** | 240 × 320, ST7789T3, 4-wire SPI, **16-pin 1.0 mm FPC**, 4 white LEDs Vf 3.0 V (R12 + R29 from VIN_SYS). Buy from LCSC and choose combined shipping with the JLC order; 35 % duty included | 5.48 | [LCSC C5329583](https://www.lcsc.com/product-detail/C5329583.html) ($4.06, 214 in stock on 2026-12-01) |
| 14 | FFC hinge cable | 0.5 mm, **16-pin**, 150 mm, Type A (same-side contacts), 10-pack | 1.00 | AliExpress, search "FFC 16pin 0.5mm 150mm type A" |
| 15 | 4 × AA holder | 1 × 4 side-by-side, **wire leads** | 1.50 | [listing](https://www.aliexpress.us/item/3256803812810146.html) |
| 16 | Speaker | 8 Ω 1 W, ≤ 20 mm round, **wire leads** | 1.00 | [listing](https://www.aliexpress.us/item/3256806804821675.html) |
| 17 | Magnets | N52 disc 6 × 2 mm (**4 used**: 2 in the body, 2 in the cover) | 5.06 | [listing](https://www.aliexpress.us/item/3256809490870867.html) |
| 18 | Hinge axle | 304 stainless tube, 6 mm OD, 250 mm | 1.10 | [listing](https://www.aliexpress.us/item/3256804035301480.html) |
| — | AliExpress shipping / duty contingency | | 3.00 | |
| | **Subtotal** | | **≈ 18.14** | |

## 4. Amazon

| # | Item | Est. $ |
|---|---|---|
| 19 | AA alkaline batteries, 8-pack ([search](https://www.amazon.com/s?k=AA+alkaline+batteries+8+pack)) | 5.50 |

## 5. Coupon plan (from your screenshots)

| Coupon | Use | Why |
|---|---|---|
| **SMT Membership $10** (over $1, valid until 2026-12-27) | ✅ Batch A (mainboard PCBA) | Largest SMT coupon that a small order qualifies for |
| **PCBA Special Offer $9** (over $1, valid until 2026-12-30) | ✅ Batch B (cover PCBA) | |
| PCBA Special Offer $6 (over $1, valid until 2026-12-30) | Spare | Use it if JLCPCB lets you stack a second SMT coupon, or for a re-spin |
| $30 off $100 / BF PCBA $15 / BF PCBA Parts $15 | ✗ | These need $100+ of PCBA; our PCBA totals ≈ $59 |
| JLCONE $8 PCB / BF 1-4L PCB $2 | ✗ | These need a PCB subtotal over $10; ours is $2 per batch |
| Stencil / PCB Layout / CNC / 3DP / JLCMC / shipping coupons | Not used in the budget | See the optional extras below |

The PCBA $6 and $9 coupons that expired on 2026-11-29 are ignored.

**Deadline:** place both batches **before 2026-12-27**.

### Optional extras your coupons make nearly free (outside the $100)

| Option | Coupon | Notes |
|---|---|---|
| **CNC-machined stainless hinge barrel/axle**, matching the anime's chrome spine | JLCONE-$20 CNC (over $1) + BF $10 CNC shipping (over $1) | Duty may still apply to the part's value (≈ $4–7) |
| **Clear resin dome lens** printed by JLC3DP | BF 3DP $10 shipping | Better optics than FDM translucent |

## 6. Budget levers (if prices come in higher)

| Lever | Saves |
|---|---|
| Use AA cells you own | 5.50 |
| Buy a cheaper magnet pack | ≈ 3–4 |
| Ship to a state with no sales tax | 0–10 % |
| Hand-solder 14 THT switches + a THT IDC header on the cover instead of using cover PCBA (≈ 72 joints) | ≈ 6 net after the $9 coupon. Not recommended |

## 7. Not counted

- Filament (Bambu): Pokédex red, matte black, light grey, silver silk, translucent blue / red / yellow / green.
- US state sales tax.
- USB-C data cable and soldering iron (assumed on hand).
