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
