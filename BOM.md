# Master Bill of Materials (Stage 6, rev C)

| | |
|---|---|
| **Date** | 2026-11-30. All prices are **search snapshots, not live quotes**: the agent that checked them could not reach jlcpcb.com or lcsc.com directly. Re-quote in JLCPCB's cart after Stage 2 |
| **Budget rule** | **≤ $100 all-in**: parts for the 2 boards JLCPCB must assemble, PCB fab, PCBA fees, the US tariff, shipping, and off-board parts. Excluded: filament and US state sales tax (0–≈ 10 % depending on your state) |
| **Matches** | [`PROJECT_SPEC.md`](PROJECT_SPEC.md) rev C |

## Bottom line

| | Total |
|---|---|
| List price, no discounts | **≈ $121** |
| Ordering the PCBs through the JLCONE desktop app ($2 promo; the website charges ≈ $4) | ≈ $116 |
| **After ≈ $14–16 of JLCPCB coupons** (public new-user: $10 SMT + $6 PCB; your own coupons may cover more) | **≈ $94–100** |
| Using AA cells you already own | Subtract another $5.50 |

The design is cut to the bone: **6 Extended-part fees**, no McMaster order, and no microSD. Hitting ≤ $100 still **depends on coupons**, because the US tariff alone is ≈ $21.

---

## 1. JLCPCB cart (one checkout: two 2-layer designs, each ≤ 100 × 100 mm, both Economic PCBA, 2 boards assembled each)

| Line | Basis | Est. $ | Source |
|---|---|---|---|
| Mainboard PCB, ≤ 94 × 100 mm, 5 pcs | Web price for ≤ 100 × 100 | 4.00 | [JLCONE app promo note](https://jlcpcb.com/help/article/jlcone-desktop-app), [3rd-party web price](https://lead-pcb.com/blog/jlcpcb-vs-pcbway/) |
| Cover PCB, ≤ 82 × 96 mm, 5 pcs | Same | 4.00 | Same |
| PCBA setup | 2 designs × $8.18 | 16.36 | [JLC PCBA price](https://jlcpcb.com/help/article/pcb-assembly-price) |
| Stencil | 2 × $1.53 | 3.06 | [JLC prototype assembly](https://jlcpcb.com/solutions/pcb-prototype-assembly) |
| Extended-part loading | 6 × $3.07 (list below) | 18.42 | [JLC PCBA FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Solder joints | ≈ 660 × $0.0016 | 1.06 | Same |
| Components for 2 assembled units | Table 2 × 2, plus ≈ $1.50 attrition / LCSC minimum-order slack | 14.76 | Table 2 |
| **Goods subtotal** | | **61.66** | |
| US duty, pre-collected | 35 % of goods | 21.58 | [JLC US tariff FAQ](https://jlcpcb.com/help/article/us-tariff-policy-faq) |
| Shipping, Global Standard Direct Line | ≈ $13–20 | 15.00 | [comparepcb](https://comparepcb.com/pcb-shipping-to-united-states) |
| **JLCPCB total, before coupons** | | **≈ 98.24** | |

**The 6 loading fees:**
- Mainboard: ESP32-S3-WROOM-1-N16, TLV62569DBVR, USB-C receptacle, FPC 18-pin 0.5 mm ZIF (one fee covers both ZIFs), JST-PH SMD 2-pin (one fee covers battery + speaker).
- Cover: FPC ZIF (charged again on the cover's separate order).
- **Contingency:** if the 2.2 µH inductor or the Schottky diode turns out not to be Basic, add $3.07 each.

## 2. Components per unit (JLC-assembled)

| # | Ref | Part | LCSC | JLC class | Qty / unit | Unit $ | Ext $ |
|---|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-S3-WROOM-1-**N16** | [C2913199](https://jlcpcb.com/partdetail/3198297-ESP32_S3_WROOM_1N16/C2913199) | Ext | 1 | 4.57 | 4.57 |
| 2 | U2 | TI **TLV62569DBVR** 2 A sync buck, 100 % duty | [C141836](https://jlcpcb.com/partdetail/C141836) | Ext | 1 | 0.15 | 0.15 |
| 3 | L1 | 2.2 µH ≥ 2 A, 4 × 4 mm (e.g. Sunlord SWPA4030S2R2MT) | [C36409](https://www.lcsc.com/product-detail/Power-Inductors_Sunlord-SWPA4030S2R2MT_C36409.html) | 🔶 Basic not confirmed | 1 | 0.05 | 0.05 |
| 4 | J1 | USB-C 16-pin receptacle (e.g. DEALON USB-TYPE-C-019) | [C2927039](https://jlcpcb.com/partdetail/USB-TYPE-C-019/C2927039) | Ext | 1 | 0.10 | 0.10 |
| 5 | J2, J3 / J4 | FPC/FFC ZIF 18-pin 0.5 mm, JUSHUO AFC07-S18FCC-00 | [C11054](https://jlcpcb.com/partdetail/JUSHUO-AFC07_S18FCC00/C11054) | Ext | 2 main + 1 cover | 0.085 | 0.26 |
| 6 | J5, J6 | JST-PH 2.0 mm 2-pin **SMD** right-angle (S2B-PH-SM4-TB) | [search](https://www.lcsc.com/search?q=S2B-PH-SM4-TB) | Ext | 2 | 0.15 | 0.30 |
| 7 | SW | Tactile switch TS-1187A-B-A-B (keys 22, lid 1, BOOT 1) | [C318884](https://jlcpcb.com/partdetail/XkbConnection-TS_1187A_B_AB/C318884) | **Basic** | 24 | 0.02 | 0.49 |
| 8 | Q3, Q4 | **AO3400A** N-FET (H-bridge low side) | [C20917](https://jlcpcb.com/partdetail/Alpha_OmegaSemicon-AO3400A/C20917) | **Basic** | 2 | 0.08 | 0.16 |
| 9 | Q1, Q2, Q5, Q6 | **AO3401A** P-FET (reverse polarity, 3V3_SW, H-bridge high side) | [C15127](https://jlcpcb.com/partdetail/Alpha_OmegaSemicon-AO3401A/C15127) | **Basic** | 4 | 0.04 | 0.16 |
| 10 | Q7, Q8 | **2N7002** (backlight, dome) | [C8545](https://jlcpcb.com/partdetail/9040-2N7002/C8545) | **Basic** | 2 | 0.013 | 0.03 |
| 11 | D1 | Schottky diode for VBUS, SS14 or B5819W | [search](https://www.lcsc.com/search?q=SS14) | 🔶 Basic to confirm | 1 | 0.03 | 0.03 |
| 12 | LEDs | 0603: blue ×2, red ×3, yellow ×2, green ×3 | JLC basic | **Basic** | 10 | 0.005 | 0.05 |
| 13 | — | Passives: ≈ 50 R/C, including 4 × 22 µF 0805 | JLC basic | **Basic** | lot | — | 0.25 |
| | | | | | **Per unit** | | **≈ 6.60** |

**Removed since rev B:**

| Part | Reason |
|---|---|
| TPS63060 ×2 | Replaced by one buck |
| MAX98357A | MOSFET H-bridge instead |
| TCA8418 | Direct GPIO matrix |
| DRV5032 | Lid switch instead |
| microSD socket | Content moved into flash |
| JST-SH | FFC through the hinge instead |
| N16R8 module | N16 (no PSRAM) instead |

Every one of these was Extended.

## 3. AliExpress (one cart; sources are listing snapshots)

| # | Item | Spec | Est. $ | Source |
|---|---|---|---|---|
| 14 | 2.8″ IPS bare panel | 240 × 320, **ST7789V**, 4-wire SPI, **18-pin 0.5 mm FPC**, backlight Vf ≤ 3.1 V | 4.60 | [listing](https://www.aliexpress.com/item/1005002073938563.html) 🔶 confirm pitch and Vf from the seller's drawing |
| 15 | FFC hinge cable | 0.5 mm, 18-pin, 150 mm, **Type A** (same-side contacts), 10-pack | 1.00 | [listing](https://www.aliexpress.us/item/3256802138445123.html) |
| 16 | 4 × AA holder | 1 × 4 side-by-side, **PH-2.0 plug** (fallback: bare leads + 2 solder joints) | 1.50 | [listing](https://www.aliexpress.us/item/3256803812810146.html) 🔶 |
| 17 | Speaker | 8 Ω 1 W, ≤ 20 mm round, **PH-2.0 plug** | 1.20 | [listing](https://www.aliexpress.us/item/3256806804821675.html) |
| 18 | Magnets | N52 disc 6 × 2 mm (2 used; smallest pack found was 30 pcs) | 5.06 | [listing](https://www.aliexpress.us/item/3256809490870867.html) |
| 19 | Hinge axle | 304 stainless tube, 6 mm OD, 250 mm | 1.10 | [listing](https://www.aliexpress.us/item/3256804035301480.html) |
| — | Shipping / import duty contingency | | 3.00 | |
| | **Subtotal** | | **17.46** | |

## 4. Amazon

| # | Item | Est. $ |
|---|---|---|
| 20 | AA alkaline batteries, 8-pack ([search](https://www.amazon.com/s?k=AA+alkaline+batteries+8+pack)) | 5.50 |

## 5. Totals and coupon plan

| Line | $ |
|---|---|
| JLCPCB, before coupons | 98.24 |
| AliExpress | 17.46 |
| Amazon | 5.50 |
| **List total** | **≈ 121.20** |
| Order the PCBs in the JLCONE app ($2 + $2 instead of $4 + $4), including duty on the difference | −5.40 |
| JLC new-user SMT coupon ($10) | −10.00 to −13.50 (the higher figure applies if duty is computed after coupons, which is unconfirmed) |
| JLC new-user PCB coupon ($6; it can only offset the ≈ $4 PCB cost) | −4.00 to −5.40 |
| **Estimated total** | **≈ $96.85 – $101.80** + state sales tax |

> ❓ **Your coupon screenshots never arrived.** Please re-attach them. Two things depend on them:
> - JLCPCB allows **one coupon per order batch**, so which coupon goes where matters.
> - Monthly $9 SMT coupons can also be stacked across the two designs if you check them out as **separate batches**.

## 6. Further budget levers (in order of preference)

| Lever | Saves (incl. duty) | Trade-off |
|---|---|---|
| Use AA cells you own | 5.50 | — |
| Buy a cheaper magnet pack, or reuse two salvaged 6 mm magnets | ≈ 3–5 | — |
| Ship to a no-sales-tax state | 0–10 % | — |
| Drop the PH connectors and solder 4 wires (battery + speaker) | 4.55 | Adds 4 solder joints |
| Program through 4 pogo pads in the battery bay instead of USB-C | ≈ 4.30 less a ≈ $3 pogo adapter | Less convenient |
| Make the cover keys conductive-rubber pads on a bare PCB (no cover PCBA order) | ≈ 17 | Needs ENIG, a pressure-clamped FFC, and loses the cover LED. Not recommended |

## 7. Not counted

- Filament (Bambu): Pokédex red, matte black, light grey, silver silk, and translucent blue / red / yellow / green.
- US state sales tax.
- A USB-C data cable (assumed on hand).
