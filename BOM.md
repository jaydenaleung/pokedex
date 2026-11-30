# Master Bill of Materials (Stage 6, rev C.1)

| | |
|---|---|
| **Date** | 2026-11-30. Prices are **search snapshots, not live quotes** (the research agent could not reach jlcpcb.com or lcsc.com directly). Re-quote in the JLCPCB cart after Stage 2 |
| **Budget rule** | **≤ $100 all-in**: parts for the 2 boards JLCPCB must assemble per design, PCB fabrication, PCBA fees, 35 % US duty, shipping, and off-board parts. Excluded: filament and US state sales tax (0–≈ 10 %) |
| **Matches** | [`PROJECT_SPEC.md`](PROJECT_SPEC.md) rev C.1 |

## Bottom line

| | Total |
|---|---|
| List price, no discounts | ≈ $113 |
| **After your coupons** (§5) | **≈ $86–92** + sales tax, leaving **≈ $8–14 of headroom** |

The only soldering you do is **4 easy through-hole joints** (battery-holder and speaker leads). Everything SMD is soldered by JLCPCB.

---

## 1. JLCPCB cart: two batches, each Economic PCBA, 2 boards assembled per design

| Line | Batch A: Mainboard | Batch B: Cover board | Source |
|---|---|---|---|
| PCB, 2-layer, ≤ 100 × 100 mm, 5 pcs (order through the **JLCONE app** for the $2 promo) | 2.00 | 2.00 | [JLCONE promo](https://jlcpcb.com/help/article/jlcone-desktop-app) |
| PCBA setup | 8.18 | 8.18 | [JLC PCBA price](https://jlcpcb.com/help/article/pcb-assembly-price) |
| Stencil | 1.53 | 1.53 | [JLC prototype assembly](https://jlcpcb.com/solutions/pcb-prototype-assembly) |
| Extended-part loading at $3.07 each | 4 parts → 12.28 | 1 part → 3.07 | [JLC PCBA FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Solder joints at $0.0016 each | ≈ 500 → 0.80 | ≈ 120 → 0.19 | Same |
| Components for 2 units, plus minimum-order and attrition slack | 13.00 | 1.70 | §2 |
| **Goods** | **37.79** | **16.67** | |
| **SMT coupon** | **−10.00** ("SMT Membership $10", valid to 12/27) | **−9.00** ("PCBA Special Offer $9", valid to 12/30) | Your coupons |
| **Goods after coupons** | **27.79** | **7.67** | |

| Cart totals | $ |
|---|---|
| Goods after coupons, A + B | 35.46 |
| US duty at 35 %, pre-collected. The $12.41 assumes duty is charged on the value after coupons; $19.06 if on the value before | 12.41 – 19.06 |
| Shipping: both batches combined in one parcel, Global Standard Direct Line | ≈ 15.00 ([comparepcb](https://comparepcb.com/pcb-shipping-to-united-states)) |
| **JLCPCB total** | **≈ 62.87 – 69.52** |

**The 5 loading fees** (special parts that carry a per-part fee):
- Batch A: ESP32-S3-WROOM-1-N16, TLV62569DBVR, USB-C, FPC 18-pin ZIF (one fee covers both ZIFs on the mainboard).
- Batch B: the FPC ZIF again.
- 🔶 **Contingency:** add $3.07 each if the 2.2 µH inductor or the SS14 Schottky diode turns out not to be a standard (Basic) part. That is still inside the headroom.

## 2. Components per unit (JLC-assembled)

| # | Ref | Part | LCSC | JLC class | Qty | Unit $ | Ext $ |
|---|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-S3-WROOM-1-**N16** | [C2913199](https://jlcpcb.com/partdetail/3198297-ESP32_S3_WROOM_1N16/C2913199) | Ext | 1 | 4.57 | 4.57 |
| 2 | U2 | TI **TLV62569DBVR** 2 A sync buck, 100 % duty | [C141836](https://jlcpcb.com/partdetail/C141836) | Ext | 1 | 0.15 | 0.15 |
| 3 | L1 | 2.2 µH ≥ 2 A, 4 × 4 mm (e.g. SWPA4030S2R2MT) | [C36409](https://www.lcsc.com/product-detail/Power-Inductors_Sunlord-SWPA4030S2R2MT_C36409.html) | 🔶 Basic? | 1 | 0.05 | 0.05 |
| 4 | J1 | USB-C 16-pin receptacle (e.g. USB-TYPE-C-019) | [C2927039](https://jlcpcb.com/partdetail/USB-TYPE-C-019/C2927039) | Ext | 1 | 0.10 | 0.10 |
| 5 | J2, J3 (main) / J4 (cover) | FPC/FFC ZIF 18-pin 0.5 mm, AFC07-S18FCC-00 | [C11054](https://jlcpcb.com/partdetail/JUSHUO-AFC07_S18FCC00/C11054) | Ext | 2 / 1 | 0.085 | 0.26 |
| 6 | SW | Tactile switch TS-1187A-B-A-B (main 10, cover 14) | [C318884](https://jlcpcb.com/partdetail/XkbConnection-TS_1187A_B_AB/C318884) | **Basic** | 24 | 0.02 | 0.49 |
| 7 | Q3, Q4 | **AO3400A** (H-bridge low side) | [C20917](https://jlcpcb.com/partdetail/Alpha_OmegaSemicon-AO3400A/C20917) | **Basic** | 2 | 0.08 | 0.16 |
| 8 | Q1, Q2, Q5, Q6 | **AO3401A** (reverse polarity, 3V3_SW, H-bridge high side) | [C15127](https://jlcpcb.com/partdetail/Alpha_OmegaSemicon-AO3401A/C15127) | **Basic** | 4 | 0.04 | 0.16 |
| 9 | Q7, Q8 | **2N7002** (backlight, dome) | [C8545](https://jlcpcb.com/partdetail/9040-2N7002/C8545) | **Basic** | 2 | 0.013 | 0.03 |
| 10 | D1 | SS14 / B5819W Schottky (VBUS) | [search](https://www.lcsc.com/search?q=SS14) | 🔶 Basic? | 1 | 0.03 | 0.03 |
| 11 | LEDs | 0603: blue ×2, red ×3, yellow ×2, green ×3 | JLC basic | **Basic** | 10 | 0.005 | 0.05 |
| 12 | — | Passives, ≈ 50 | JLC basic | **Basic** | lot | — | 0.25 |
| | | | | | | **Per unit** | **≈ 6.30** |

**Through-hole pads (no part, nothing for JLC to place):** `BAT+`/`BAT−` and `SPK+`/`SPK−`. Each is a 1.0 mm plated hole with a strain-relief slot beside it.

## 3. AliExpress (one cart; sources are listing snapshots)

| # | Item | Spec | Est. $ | Source |
|---|---|---|---|---|
| 13 | 2.8″ IPS bare panel | 240 × 320, ST7789V, 4-wire SPI, **18-pin 0.5 mm FPC**, backlight Vf ≤ 3.1 V | 4.60 | [listing](https://www.aliexpress.com/item/1005002073938563.html) 🔶 confirm pitch and Vf |
| 14 | FFC hinge cable | 0.5 mm, 18-pin, 150 mm, Type A (same-side contacts), 10-pack | 1.00 | [listing](https://www.aliexpress.us/item/3256802138445123.html) |
| 15 | 4 × AA holder | 1 × 4 side-by-side, **wire leads** | 1.50 | [listing](https://www.aliexpress.us/item/3256803812810146.html) |
| 16 | Speaker | 8 Ω 1 W, ≤ 20 mm round, **wire leads** | 1.00 | [listing](https://www.aliexpress.us/item/3256806804821675.html) |
| 17 | Magnets | N52 disc 6 × 2 mm (2 used) | 5.06 | [listing](https://www.aliexpress.us/item/3256809490870867.html) |
| 18 | Hinge axle | 304 stainless tube, 6 mm OD, 250 mm | 1.10 | [listing](https://www.aliexpress.us/item/3256804035301480.html) |
| — | Shipping / duty contingency | | 3.00 | |
| | **Subtotal** | | **17.26** | |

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
| $30 off $100 / BF PCBA $15 / BF PCBA Parts $15 | ✗ | These need $100+ of PCBA; our PCBA totals ≈ $54 |
| JLCONE $8 PCB / BF 1-4L PCB $2 | ✗ | These need a PCB subtotal over $10; ours is $2 per batch |
| Stencil / PCB Layout / CNC / 3DP / JLCMC / shipping coupons | Not used in the budget | See the optional extras below |

The PCBA $6 and $9 coupons that expired on 2026-11-29 are ignored.

**Deadline:** place both batches **before 2026-12-27**.

### Optional extras your coupons make nearly free (outside the $100)

| Option | Coupon | Notes |
|---|---|---|
| **JLC's PCB layout service** | **BF Layout Special $100** (over $0.10, until 2026-12-11) | JLC engineers route the board from our schematic and netlist. This is a fallback for Stage 2 while the EasyEDA Pro MCP server is offline. ⚠️ The deadline is close |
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
