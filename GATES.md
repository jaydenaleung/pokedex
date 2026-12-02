# Gate log

Human-verification gates from `HANDOFF_PROMPT.md` §D, with the answers given.

## D0 — before the first EasyEDA design command (2026-11-30)

| Item | Result / decision |
|---|---|
| `easyeda-pro doctor` | `ok: true` · endpoint `EasyEDAPro3878daa5` · bridge 4.1.105.0339a6cd · `versionMatch: true` · `connected: true` · `resultChannel: true` |
| Client mode | HALF_OFFLINE; `APP_PROJECT_DIR` = `C:/Users/Jayde/Documents/EasyEDA-Pro/projects` (empty at D0) |
| EasyEDA project | **One project, two PCBs** (`pokedex`): mainboard + cover as two PCB documents, each with its own schematic. Gerbers/BOM/CPL exported per board, ordered as two Economic PCBA batches |
| `--ext-uuid eda` | **Allowed** (per the CLI guide). Writes restricted to the EasyEDA project folder and this repo's `hardware/` |
| Stage 3 CAD route | **Hybrid.** FeatureScript in `mechanical/featurescript/*.fs` pushed to one Onshape document the user creates; the same parts built locally with build123d from the same parameter table for STL/STEP export, mesh and interference checks. (The Onshape MCP has no document-create, export or interference tools.) |
| Onshape plan / usage | 2,500 calls/yr personal allowance, cycle 2026-09-07 → 2027-09-07; 1 call used at D0 |
| Onshape budget | **≈ 2,249 calls** (remaining − 10 % reserve). Checkpoint at ≈ 1,125; **hard stop (D6) at ≈ 2,024** |

## D5 — Stage 2 part changes (2026-11-30)

Details in `hardware/PART_SELECTION.md`.

| Item | Decision |
|---|---|
| Buck | **TPS629210DRLR** (C5219301) replaces TLV62569 (VIN max 5.5 V < 6.4 V of fresh 4 × AA). Extended count unchanged |
| Inductor | **SMNR4020-2.2UH** (C135262) approved as an Extended part (+$3.07 + duty) → mainboard has 5 Extended parts, cover 1 |
| Display | **Tailor Pixels TTH028BVS-01** (16-pin FPC). Both ZIFs and the hinge FFC become **16-pin, AFC07-S16FCC-00 (C11053)**. User to confirm 0.5 mm pitch with the seller |
| LEDs | (no gate) All Basic: white C2290 behind the blue dome; red C2286; yellow C2296 (0805); green C2297 (0805) |
| Budget | Estimate ≈ $92–98 all-in after coupons |
| ZIF / FFC | (autonomous) **ZX-0.5FPC-2H-HFJ16P (C19191130)**: 16P 0.5 mm **double-sided-contact** flip-top ZIF for J2/J3/J4, so the FPC/FFC contact side can't be wrong. Hinge spares 13–14 grounded |
| USB-C | (autonomous) **TYPE-C-31-M-12 (C165948)** replaces USB-TYPE-C-019: the old part's symbol pins didn't match its footprint pads (ERC PIN2PAD) |
| Display TE | (autonomous) Panel TE → GPIO48 (was a spare test pad), for tear-free LVGL flushes |

## Status at usage-limit stop (2026-11-30)

| Stage | State |
|---|---|
| 2 PCBs | Schematics ERC 0, netlist check PASS. Cover board routed: DRC 0, ratlines 0. **Mainboard routing still in progress** (`hardware/tools/router.py mainboard`, log in `hardware/routing/mainboard_router.log`); then import with `pcb_import_routes_mainboard.js`, DRC, Gerber/BOM/CPL export, BOM.md re-price |
| 3 Enclosure | build123d model + checks PASS (`mechanical/CHECKS.md`). FeatureScript generated (`mechanical/featurescript/pokedex.fs`), **not pushed**: needs your Onshape document URL. API calls used: 2 |
| 4 Print | 44 STLs + `print/PRINT_SETTINGS.md` (D3 ready for review) |
| 5 Firmware | `pio run` SUCCESS (0 project warnings), host tests 108/108. `arduino-cli compile` not run (not installed) |
| 7 Manual | Not written yet |

Open questions: (1) Onshape document URL for the FeatureScript push; (2) confirm TTH028BVS-01 FPC pitch 0.5 mm and pin-1 side; (3) D2 board review once the mainboard is routed; (4) OK to install arduino-cli.

## Session 2 decisions (2026-11-30, user answers: Onshape URL given, research delegated, arduino-cli OK, D2 OK)

| Item | Decision |
|---|---|
| Onshape | Feature Studio "Pokedex enclosure (generated)" created in document af86bfc4…, element c5838a3693cd6fd21a10abf1 (feature tested OK in a real Part Studio first). API used: 25 / 2,500 |
| Display | TTH028BVS-01 confirmed: 0.5 mm pitch, 0.3 mm contacts, pin 1 on the right (front view, tail down) — `hardware/PART_SELECTION.md` |
| Backlight | (autonomous) R12 22 Ω 1206 from VIN_SYS instead of 2.2 Ω from 3V3_SW (Vf 3.2 V needs headroom); firmware battery-compensated PWM |
| Mainboard | (autonomous) placement reworked for routability: ESP32 decoupling above pin 1, debug pads J5 moved to (88.5, 50), D1/C5 near the USB-C; GND routed as pad stubs + vias into both pours |

## Session 2 status (2026-11-30, end)

| Stage | State |
|---|---|
| 2 PCBs | **Both boards routed. EasyEDA DRC 0 errors, 0 ratlines.** Mainboard: 2,118 track segments, 234 vias; Gerber/BOM/CPL/PDF in `hardware/mainboard/`, JLC BOM/CPL 74 placements. Cover: unchanged (DRC 0) |
| Spec | Rev C.3: GPIO map re-assigned for routability (`hardware/tools/pin_assign.py`), BOOT/J5/VBAT divider moved, panel NC and USB SBU pins as single-pin stubs (5 intended ERC "dangling" warnings) |
| 3/4 | Enclosure checks re-run after the BOOT move: PASS, 0 clashes |
| 5 Firmware | `pio run` SUCCESS and `arduino-cli compile` SUCCESS with the C.3 pin map; host tests 108/108 |
| BOM | Live JLC prices: ≈ $91–98 after coupons with batteries bought (≈ $86–92 with your own AA), **plus TTH028BVS-01 shipping (unknown)** |

**Ground on the mainboard is routed as tracks.** The headless EasyEDA session cannot fill copper pours (pour rebuild, fills and regions all fail without the editor canvas), so the GND pours in the project are outlines only; GND connectivity is proven by tracks and DRC. If you open the PCB in the EasyEDA app and press *Rebuild Copper Region* (Shift+B), the pours fill and add ground plane on both layers — recommended before ordering; re-run DRC afterwards.

Open questions: (1) TTH028BVS-01 shipping cost from Tailor Pixels decides whether the budget holds; (2) rebuild the pours in the EasyEDA app before ordering (D1 is yours: no orders placed); (3) Onshape: add the "Pokedex enclosure" feature to your Part Studio (element c5838a3693cd6fd21a10abf1).

## Session 3 decisions (2026-12-01, user: "keep it to buyers I know"; "switch the design to the HS24CG003-ARX")

| Item | Decision |
|---|---|
| Display | **HS HS24CG003-ARX (LCSC C5329583)**, 2.4″ IPS, replaces TTH028BVS-01 (rev C.4, see PROJECT_SPEC.md) |
| J2 | (autonomous) HDGC 1.0-B-16PWB C2915496, 1.0 mm dual-contact right angle (+1 Extended fee) |
| Backlight | (autonomous) R12 + R29 = 2 × 22 Ω Basic in series (panel 80 mA abs. max); firmware BL_R = 44 |
| Body | 28.5 mm deep for the thicker panel (3.9 mm assumed) |
| Result | Mainboard re-routed: EasyEDA DRC 0, ratlines 0. Enclosure checks PASS. Budget ≈ $97–104 after coupons with batteries bought, ≈ $92–99 with your own AA |

Open questions: (1) confirm the panel thickness on arrival (3.9 mm assumed; the pocket depth is `z_stack_main.tft` in `hardware/tools/make_dimensions.py`); (2) rebuild the pours in the EasyEDA app before ordering; (3) the Onshape Feature Studio still holds the 2.8″ version: re-push `mechanical/featurescript/pokedex.fs` when you want it in Onshape.
