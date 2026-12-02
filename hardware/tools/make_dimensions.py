"""Write PCB_DIMENSIONS.json — the single mechanical interface between the PCBs and the enclosure.

Sources: hardware/netlist/layout.py (placement, outlines, holes) and the EasyEDA export
hardware/routing/<board>_pads.json (real footprint bounding boxes). Units mm, PROJECT_SPEC §5 frame:
mainboard in main-body coordinates (origin = front-face bottom-left, X right, Y up, Z toward user,
Z = 0 at the PCB top copper); cover board in cover coordinates (X = 0 at the hinge edge, cover open).
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import design  # noqa: E402
import layout  # noqa: E402

MIL = 0.0254

HEIGHTS = {  # component height above the board, mm (datasheets / 3D models)
    "U1": 3.1, "J1": 3.26, "J2": 2.0, "J3": 2.0, "J4": 2.0, "L1": 2.0, "SW": 1.5, "D1": 2.3,
}
KEY_LABELS = {p["ref"]: p.get("value", "") for p in design.MAIN + design.COVER if p["ref"].startswith("SW")}


def bboxes(name):
    d = json.loads((ROOT / "routing" / f"{name}_pads.json").read_text())
    out = {}
    for c in d["comps"]:
        b = c["bbox"]
        out[c["ref"]] = [round(b["minX"] * MIL, 2), round(b["minY"] * MIL, 2), round(b["maxX"] * MIL, 2), round(b["maxY"] * MIL, 2)]
    return out


def board(name, outline, parts, holes, src):
    bb = bboxes(name)
    comps = []
    for ref, (x, y, rot) in parts.items():
        p = next(q for q in src if q["ref"] == ref)
        kind = ("switch" if ref.startswith("SW") else "led" if ref.startswith("D") and p["lcsc"] != design.SS14
                else "zif" if p["lcsc"] == design.ZIF16 else "usb_c" if ref == "J1" and name == "mainboard"
                else "tht_pads" if p.get("bom") is False else "mcu" if ref == "U1" else "part")
        h = HEIGHTS.get(ref if name == "mainboard" or kind == "zif" else "-", HEIGHTS["SW"] if kind == "switch" else 0.8 if kind == "led"
                        else 1.5 if kind == "tht_pads" else 1.3)   # THT pads: no header fitted; 1.5 = solder joint + wire bend
        c = {"ref": ref, "kind": kind, "x": x, "y": y, "rot": rot, "bbox": bb.get(ref), "height": h}
        if kind == "switch":
            c["label"] = KEY_LABELS.get(ref, "")
            c["actuator"] = {"dia": 2.0, "travel": 0.25, "height": 1.5}
        if kind == "led":
            c["color"] = {design.LED_RED: "red", design.LED_WHITE: "white", design.LED_YEL: "yellow",
                          design.LED_GRN: "green"}[p["lcsc"]]
        if kind == "zif":
            c["cable_from"] = {270: "+X", 90: "-X", 0: "+Y", 180: "-Y"}[rot]
        if kind == "tht_pads":
            c["pitch"] = 2.54
            c["hole"] = 1.1
            c["function"] = p.get("value")
        comps.append(c)
    return {
        "outline": [list(p) for p in outline],
        "thickness": 1.6,
        "smd_side": "top (faces the user)",
        "holes_npth": [{"x": x, "y": y, "d": d, "use": u} for x, y, d, u in holes],
        "components": comps,
    }


def main():
    main_b = board("mainboard", layout.MAIN_OUTLINE, layout.MAIN, layout.MAIN_HOLES, design.MAIN)
    cover_b = board("cover", layout.COVER_OUTLINE, layout.COVER, layout.COVER_HOLES, design.COVER)
    out = {
        "rev": "C.2",
        "units": "mm",
        "frames": {
            "main": "main-body front face: origin bottom-left, X right, Y up, Z toward the user; Z=0 at mainboard top copper",
            "cover": "cover open: X=0 at the hinge edge, Y=0 at the cover bottom; Z=0 at cover-board top copper",
        },
        "envelope": {
            "main_body": {"w": 100, "h": 136, "d": 28.5, "top_band_y": [112, 136]},
            "cover": {"w": 88, "h": 104, "d": 7.5, "hinge_chamfer": 16},
            "hinge": {"axis_x": 106, "y": [4, 108], "barrel_d": 12, "tube_od": 6.0},
            "z_stack_main": {"front_plate": 1.6, "tft": 3.9, "spacer": 3.5, "pcb": 1.6, "aa_holder": 16.0, "rear_shell": 1.6,
                             "note": "spacer raised 2.5 -> 3.5 mm: the ESP32 module (3.1 mm) sits under the TFT"},
            "z_stack_cover": {"inner_plate": 1.5, "caps": 0.8, "switch": 1.5, "pcb": 1.6, "gap": 0.4, "outer_shell": 1.6},
        },
        "mainboard": main_b,
        "cover": cover_b,
        "display": {"part": "HS HS24CG003-ARX (LCSC C5329583)", "module": [60.26, 42.72, 3.9], "active": [48.96, 36.72],
                    "center": list(layout.TFT["center"]), "orientation": "landscape, 16-pin 1.0 mm FPC (17.9 mm tail) exits the RIGHT short edge (+X), folds 180° under the panel into J2 at (66.5, 69); thickness 3.9 mm assumed (with the resistive touch layer) - verify on the part",
                    "window": {"center": [48, 78], "size": [50.2, 38.0]}},
        "front_features": {
            "dome": {"center": [20, 124], "lens_d": 22, "ring_d": 28, "leds": ["D2", "D3"]},
            "lights_ryg": {"centers": [[42, 130], [50, 130], [58, 130]], "d": 4, "leds": ["D4", "D5", "D6"]},
            "red_dots": {"centers": [[42, 104.5], [54, 104.5]], "d": 2, "leds": ["D7", "D8"],
                         "note": "moved up from Y 103: the TFT module ends at Y 103"},
            "bezel": {"center": [48, 76], "size": [74, 60]},
            "speaker_grille": {"center": [74, 51], "slots": 5, "size": [10, 6]},
            "menu_button": {"center": [16, 50], "d": 5, "switch": "SW8"},
            "a_button": {"center": [16, 26], "d": 16, "switch": "SW5"},
            "pills": {"red": {"center": [38, 36], "size": [16, 4], "switch": "SW6"},
                      "blue": {"center": [58, 36], "size": [16, 4], "switch": "SW7"}},
            "green_window": {"center": [48, 19], "size": [30, 12], "leds": ["D9", "D10"]},
            "dpad": {"center": [82, 22], "size": 24, "switches": {"up": "SW1", "down": "SW2", "left": "SW3", "right": "SW4"}},
            "usb_c_slot": {"wall": "left", "y": 92, "size": [9.5, 3.8], "z_center": 1.6},
            "lid_plunger": {"center": [92, 100], "d": 3, "switch": "SW9"},
            "boot_button": {"center": [39.5, 57.5], "access": "internal (shell open)"},
        },
        "speaker": {"d": 15, "h": 4.0, "center": [74, 45], "leads_to": "J7"},
        "battery_bay": {"holder": "1 x 4 AA side-by-side, wire leads", "outer": [62, 57, 15.5], "center": [50, 36],
                        "door": {"center": [50, 36], "size": [68, 62]}, "leads_to": "J6"},
        "magnets": {"type": "N52 disc 6 x 2 mm", "main": [[15.5, 7], [15.5, 40]], "cover": [[84.5, 3], [84.5, 36]],
                    "note": "closed: cover Xc maps to main X = 100 - Xc; Yc maps to Y = Yc + 4"},
        "snap_clips": {"main_edges": [[3, 60], [97, 40], [30, 10], [70, 110]], "board_edge_keepout": 1.5},
        "hinge_ffc": {"pins": 16, "pitch": 0.5, "type": "A (same side)", "length": 150, "main_zif": "J3", "cover_zif": "J4",
                      "mapping": "cover pin k = main pin 17-k"},
    }
    p = ROOT.parent / "PCB_DIMENSIONS.json"
    p.write_text(json.dumps(out, indent=1))
    print(p, "written:", len(main_b["components"]), "+", len(cover_b["components"]), "components")


if __name__ == "__main__":
    main()
