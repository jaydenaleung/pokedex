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
