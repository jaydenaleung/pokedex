"""Generate print/PRINT_SETTINGS.md from the STL set (volumes from trimesh) — keeps docs and files in sync."""
import pathlib
import re

import trimesh

HERE = pathlib.Path(__file__).parent
STL = HERE / "stl"

# filament per colour suffix: (material, colour, density g/cm3)
FIL = {
    "red": ("PLA Matte", "Pokédex red (e.g. Bambu PLA Matte Scarlet Red)", 1.31),
    "lightgrey_bezel": ("PLA Matte", "Light grey (Ash Grey)", 1.31),
    "black_surround": ("PLA Matte", "Charcoal / black", 1.31),
    "black_screen": ("PLA Matte", "Charcoal / black", 1.31),
    "black": ("PLA Matte", "Charcoal / black", 1.31),
    "silver_ring": ("PLA Silk", "Silver", 1.24),
    "blue": ("PLA Basic", "Blue (Cobalt / Blue)", 1.24),
    "white": ("PLA Basic", "White", 1.24),
    "translucent_blue": ("PETG Translucent", "Translucent blue", 1.27),
    "translucent_red": ("PETG Translucent", "Translucent red", 1.27),
    "translucent_yellow": ("PETG Translucent", "Translucent yellow / orange", 1.27),
    "translucent_green": ("PETG Translucent", "Translucent green", 1.27),
    "any": ("PLA Basic", "any colour", 1.24),
}
# filament -> H2C hotend slot (one filament per hotend = no colour purge on the tool-changer)
SLOT = {"PLA Matte|Pokédex": "H1", "PLA Matte|Light": "H2", "PLA Matte|Charcoal": "H3", "PLA Silk|Silver": "H4",
        "PLA Basic|Blue": "H5", "PLA Basic|White": "H6", "PETG Translucent": "H7 (swap spool per colour)", "PLA Basic|any": "any"}

# per-part profile: (layer, walls, top/bottom, infill, pattern, notes)
PROFILES = [
    (r"^main_front__", (0.16, 3, "5/4", "15 %", "gyroid", "Face-down multi-colour object (4 bodies). Load all 4 STLs together → \"load as one object with parts\"; assign filaments per part. Textured PEI gives the anime satin face; no ironing needed on the face (it is the bottom). Seam: rear/aligned on the inner wall. Slow first layer 40 mm/s (inlay registration).")),
    (r"^cover_inner__", (0.16, 3, "5/4", "15 %", "gyroid", "Face-down multi-colour object (red + black screen inlay). Same handling as main_front.")),
    (r"^main_rear__", (0.2, 3, "5/4", "15 %", "gyroid", "Back face down. Snap hooks: the lip prints vertically — 4 walls so the hooks are solid. Seam: aligned to the hinge-side corner.")),
    (r"^cover_outer__", (0.2, 3, "5/4", "15 %", "gyroid", "Outer face down. Ironing OFF (face is on the plate). Seam on the hinge edge.")),
    (r"^battery_door__", (0.2, 4, "5/5", "40 %", "grid", "Outer face down; latch arm 100 % solid (4 walls cover it).")),
    (r"^hinge_", (0.12, 4, "6/6", "100 %", "—", "Knuckles: 100 % infill, 4 walls (spec). Axis vertical as exported. After printing ream K1 with a 5.9 mm drill (press fit) and K2/K3/K4 with a 6.4 mm drill (running fit).")),
    (r"^(a_button|pill_|menu_button|dpad|lid_plunger|keycap_)", (0.12, 3, "6/5", "100 %", "—", "Top face down (smooth face on the plate). Flange is a 0.8 mm overhang — prints without support at 0.12 mm layers.")),
    (r"^(light_|red_dots|green_window|dome_lightguide|cover_light)", (0.12, 2, "4/4", "100 %", "concentric", "Translucent: 100 % infill, concentric/aligned lines, slow first layer 30 mm/s, fan 30 %, no ironing — clearest light. Lay as exported.")),
    (r"^dome_lens__", (0.08, 2, "6/4", "100 %", "concentric", "Flat back down. 0.08 mm layers for a smooth dome; optional: replace with a JLC3DP clear-resin lens (BOM optional).")),
    (r"^coupon_", (0.16, 3, "5/4", "30 %", "grid", "Test coupon — print first.")),
]

PLATES = [
    ("Plate 0 — test coupons (print first)", r"^coupon_|^keycap_1__"),
    ("Plate 1 — main front (multi-colour: red, light grey, black, silver)", r"^main_front__"),
    ("Plate 2 — cover inner (multi-colour: red, black)", r"^cover_inner__"),
    ("Plate 3 — red structure", r"^(main_rear|battery_door|cover_outer|hinge_|menu_button|pill_red)"),
    ("Plate 4 — buttons & keys (black, blue, white)", r"^(a_button|dpad|lid_plunger|keycap_|pill_blue)"),
    ("Plate 5 — light guides (translucent PETG)", r"^(light_|red_dots|green_window|dome_|cover_light)"),
]


def profile(name):
    for pat, prof in PROFILES:
        if re.search(pat, name):
            return prof
    raise KeyError(name)


def colour(name):
    return name.split("__", 1)[1].rsplit(".", 1)[0]


def slot(mat, col):
    for k, v in SLOT.items():
        m, c = (k.split("|") + [""])[:2]
        if mat == m and col.startswith(c):
            return v
    return "—"


def main():
    rows, plates = [], {p[0]: [] for p in PLATES}
    for f in sorted(STL.glob("*.stl")):
        m = trimesh.load(f, force="mesh")
        name = f.stem
        cname = colour(f.name)
        mat, col, rho = FIL[cname]
        lay, walls, tb, inf, pat, note = profile(name)
        frac = 1.0 if inf == "100 %" else min(1.0, 0.45 + 0.55 * float(inf.split()[0]) / 100)
        grams = m.volume / 1000 * rho * frac
        minutes = m.volume / 1000 * frac / (0.9 if lay <= 0.12 else 1.6) * 60 / 60 * 6 + 2   # empirical: ~6 min/cm3 + 2 min
        r = dict(name=f.name, mat=mat, col=col, slot=slot(mat, col), lay=lay, walls=walls, tb=tb, inf=inf, pat=pat,
                 note=note, grams=grams, minutes=minutes, ext=m.extents, vol=m.volume)
        rows.append(r)
        for title, pp in PLATES:
            if re.search(pp, name):
                plates[title].append(r)
                break
    L = ["# Print settings — Bambu Lab H2C (rev C.2)", "",
         "Generated by `print/make_print_settings.py` from the STLs in `print/stl/` (exported by "
         "`mechanical/cad/export_and_check.py`, which also verifies every mesh is watertight and fits the H2C).",
         "You slice in Bambu Studio yourself — **nothing here talks to the printer.**", "",
         "## Global settings (all parts unless the table says otherwise)", "",
         "| Setting | Value |", "|---|---|",
         "| Printer / nozzle | Bambu Lab H2C, 0.4 mm hardened steel nozzles |",
         "| Plate | Textured PEI for PLA (satin anime finish); Smooth PEI + glue stick for PETG |",
         "| Bed temperature | PLA 55 °C · PETG 70 °C |",
         "| Supports | **None.** Every STL is exported in its support-free print orientation |",
         "| Brim | None, except hinge knuckles and light guides: 3 mm brim (tall / small footprint) |",
         "| Seam | Aligned, back/hidden edge (see notes) |",
         "| Units / orientation | mm; STLs are already in print orientation, Z = 0 on the plate |",
         "| Multi-colour objects | Select all STLs of one object (same `<part>__` prefix) → *Load as one object with parts*. Origins are shared, so the bodies stay registered |",
         "| Tool-changer | One filament per hotend (table column *H2C hotend*) → colour swaps are hotend swaps, not purges. Prime tower: on, 5 mm³ flush |",
         "",
         "## Filament → hotend map", "", "| Filament | Colour | H2C hotend |", "|---|---|---|"]
    seen = set()
    for r in rows:
        k = (r["mat"], r["col"])
        if k not in seen:
            seen.add(k)
            L.append(f"| {r['mat']} | {r['col']} | {r['slot']} |")
    L += ["", "## Per-part settings", "",
          "| STL | Filament | Colour | Hotend | Layer | Walls | Top/bottom | Infill | Notes |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| `{r['name']}` | {r['mat']} | {r['col']} | {r['slot']} | {r['lay']} | {r['walls']} | {r['tb']} | "
                 f"{r['inf']} {r['pat'] if r['pat'] != '—' else ''} | {r['note']} |")
    L += ["", "## Plates (grouping, estimated time and mass)", "",
          "Estimates come from mesh volume × infill fraction (≈ 6 min/cm³ at 0.16–0.2 mm, slower for fine layers, "
          "+ tool-change time); Bambu Studio's own estimate will be more accurate.", "",
          "| Plate | Parts | Filaments | Est. mass | Est. time |", "|---|---|---|---|---|"]
    tot_g = tot_m = 0
    for title, _ in PLATES:
        rs = plates[title]
        if not rs:
            continue
        g = sum(r["grams"] for r in rs)
        mins = sum(r["minutes"] for r in rs) + 4 * (len({r['slot'] for r in rs}) - 1)
        tot_g += g
        tot_m += mins
        L.append(f"| {title} | {', '.join('`' + r['name'] + '`' for r in rs)} | {', '.join(sorted({r['mat'] + ' ' + r['col'].split(' (')[0] for r in rs}))} | "
                 f"{g:.0f} g | {mins / 60:.1f} h |")
    L += [f"| **Total** | {len(rows)} STLs | | **{tot_g:.0f} g** | **{tot_m / 60:.1f} h** |", ""]
    L += ["## Test prints — run these first", "",
          "1. **Tolerance coupon** (`coupon_tolerance__any.stl`): snap the Ø5 pegs off; they should slide into the 0.2 hole "
          "with light friction and fall through the 0.3 / 0.4 holes. If 0.2 is tight, add 0.05 mm X-Y hole compensation.",
          "2. **Snap-clip coupon** (`coupon_snap_clip__red.stl`): push the hook strip into the window strip; it should click "
          "and hold. If it cracks, print the rear shell with 5 walls.",
          "3. **Hinge + 6 mm tube** (`coupon_hinge__red.stl`): after reaming, the tube must press into the 5.95 bore "
          "(drop of CA) and turn freely in the 6.4 bore.",
          "4. **FFC slot** (`coupon_ffc_slot__any.stl`): the 16-pin 0.5 mm FFC (9.0 mm wide, 0.3 mm thick) should pass the "
          "9.4 × 1.0 slot without catching; that is the size used in the hinge knuckle.",
          "5. **Key-cap fit** (`coupon_keycap_fit__red.stl` + `keycap_1__blue.stl`): the cap must drop through the 11 × 9 hole "
          "without binding and be retained by its flange.", "",
          "## Post-processing", "",
          "* Ream the hinge bores: **5.9 mm drill** through K1 (press fit for the 6 mm stainless tube, add a drop of CA), "
          "**6.4 mm drill** through K2, K3, K4 (running fit). Turn the drill by hand.",
          "* Deburr the FFC entry slot and the 220° window of K3 with a needle file — the FFC must not touch a sharp edge.",
          "* Press the 6 × 2 mm N52 magnets into the four pockets (main front ×2, cover inner ×2) with the poles **attracting** "
          "when the lid is closed; a drop of CA each. Check polarity before gluing.",
          "* Light guides: lightly sand the LED-side faces with 400-grit to diffuse; leave the visible lens faces glossy.",
          "* If the lid plunger sits proud by more than 0.35 mm, sand its top until the closed lid presses the switch with a "
          "click and no strain.", ""]
    (HERE / "PRINT_SETTINGS.md").write_text("\n".join(L), encoding="utf-8")
    print(f"PRINT_SETTINGS.md: {len(rows)} STLs, {tot_g:.0f} g, {tot_m / 60:.1f} h")


if __name__ == "__main__":
    main()
