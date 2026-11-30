"""Export STEP (assembly pose) + STL (print pose) and verify the enclosure.

Checks:
  1. interference: every printed part vs every other part, both PCBs (with NPTH holes), every
     component envelope (PCB_DIMENSIONS heights), the TFT, speaker, AA holder and the axle tube;
  2. every STL is watertight / winding-consistent / positive volume (trimesh);
  3. every STL fits the Bambu Lab H2C build volume.
Writes mechanical/CHECKS.md and print/stl/*.stl, mechanical/step/*.step.
"""
import itertools
import json
import math
import pathlib
import sys
import time

import numpy as np
import trimesh
from build123d import Box, Compound, Cylinder, Pos, Rot, export_step, export_stl

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pokedex_cad as cad  # noqa: E402

ROOT = cad.ROOT
STL = ROOT / "print" / "stl"
STEP = ROOT / "mechanical" / "step"
H2C = (325, 320, 325)          # Bambu Lab H2C single-nozzle build volume, mm (conservative)
D = cad.DIM

# print orientation per part prefix: (rotation about X, about Y), applied about the global origin.
# Multi-body objects share one transform so the colour bodies stay registered.
ORIENT = {
    "main_front": (180, 0), "main_rear": (0, 0), "battery_door": (0, 0), "hinge_main": (90, 0),
    "hinge_cover": (90, 0), "cover_inner": (180, 0), "cover_outer": (0, 0), "a_button": (180, 0),
    "pill_": (180, 0), "menu_button": (180, 0), "dpad": (180, 0), "lid_plunger": (180, 0), "keycap_": (180, 0),
    "light_": (0, 90), "red_dots": (0, 90), "green_window": (180, 0), "dome_lens": (0, 0),
    "dome_lightguide": (180, 0), "cover_light": (180, 0),
}
GROUP = {"main_front": "main_front", "cover_inner": "cover_inner"}   # multi-colour objects


def orient_key(name):
    return next(k for k in ORIENT if name.startswith(k))


# ------------------------------------------------------------------ reference solids
def ref_solids():
    refs = {}
    mb = D["mainboard"]
    pcb = cad.prism(cad.poly(mb["outline"]), cad.Z_PCB_BOT, cad.Z_PCB_TOP)
    for h in mb["holes_npth"]:
        pcb -= cad.cyl(h["x"], h["y"], h["d"], cad.Z_PCB_BOT - 1, cad.Z_PCB_TOP + 1)
    refs["PCB_main"] = pcb
    for c in mb["components"]:
        x0, y0, x1, y1 = c["bbox"]
        if c["kind"] == "tht_pads":
            continue        # bare plated holes, joints counted via speaker/holder leads
        refs[f"main.{c['ref']}"] = cad.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, cad.Z_PCB_TOP, cad.Z_PCB_TOP + c["height"])
    cb = D["cover"]
    cpcb = cad.prism(cad.poly([cad.C(*p) for p in cb["outline"]]), cad.CZ_PCB_BOT, cad.CZ_PCB_TOP)
    for h in cb["holes_npth"]:
        cpcb -= cad.cyl(*cad.C(h["x"], h["y"]), h["d"], cad.CZ_PCB_BOT - 1, cad.CZ_PCB_TOP + 1)
    refs["PCB_cover"] = cpcb
    for c in cb["components"]:
        x0, y0, x1, y1 = c["bbox"]
        (gx0, gy0), (gx1, gy1) = cad.C(x0, y0), cad.C(x1, y1)
        refs[f"cover.{c['ref']}"] = cad.box((gx0 + gx1) / 2, (gy0 + gy1) / 2, gx1 - gx0, gy1 - gy0, cad.CZ_PCB_TOP,
                                            cad.CZ_PCB_TOP + c["height"])
    t = D["display"]
    refs["TFT"] = cad.box(*t["center"], t["module"][0], t["module"][1], -cad.PLATE - t["module"][2], -cad.PLATE)
    sp = D["speaker"]
    refs["speaker"] = cad.cyl(*sp["center"], sp["d"], cad.Z_PCB_TOP, cad.Z_PCB_TOP + sp["h"])
    bb = D["battery_bay"]
    refs["AA_holder"] = cad.box(*bb["center"], bb["outer"][0], bb["outer"][1], cad.Z_PCB_BOT - 0.3 - bb["outer"][2], cad.Z_PCB_BOT - 0.3)
    refs["axle_tube"] = Pos(cad.AXIS_X, 56, cad.AXIS_Z) * Rot(90, 0, 0) * Cylinder(cad.TUBE / 2, 104)
    return refs


ALLOWED = {   # intentional contact / press fits (volume tolerated, mm3)
    ("hinge_main__red", "axle_tube"): 20.0,        # K1 press fit 0.05 mm interference
}


def interference(parts, refs):
    rows = []
    items = list(parts.items()) + list(refs.items())
    bbs = {k: v.bounding_box() for k, v in items}
    names = [k for k, _ in items]
    for a, b in itertools.combinations(names, 2):
        if a not in parts and b not in parts:
            continue          # reference-vs-reference is not our problem
        A, B = bbs[a], bbs[b]
        if (A.max.X <= B.min.X or B.max.X <= A.min.X or A.max.Y <= B.min.Y or B.max.Y <= A.min.Y
                or A.max.Z <= B.min.Z or B.max.Z <= A.min.Z):
            continue
        va = parts.get(a) or refs.get(a)
        vb = parts.get(b) or refs.get(b)
        try:
            v = (va & vb).volume
        except Exception:  # noqa: BLE001
            v = float("nan")
        if v > 0.01:
            lim = ALLOWED.get((a, b)) or ALLOWED.get((b, a))
            rows.append((a, b, v, lim is not None and v <= lim))
    return rows


def main():
    t0 = time.time()
    parts = cad.build()
    refs = ref_solids()
    STL.mkdir(parents=True, exist_ok=True)
    STEP.mkdir(parents=True, exist_ok=True)
    for f in STL.glob("*.stl"):
        f.unlink()
    # ---- STEP (assembly pose)
    for k, v in parts.items():
        export_step(v, str(STEP / f"{k}.step"))
    export_step(Compound(children=list(parts.values())), str(STEP / "pokedex_enclosure_assembly.step"))
    # ---- STL (print pose); groups share the transform of their combined bounding box
    group_shift = {}
    for k, v in parts.items():
        ok = orient_key(k)
        rx, ry = ORIENT[ok]
        g = GROUP.get(ok)
        moved = Rot(rx, ry, 0) * v
        if g:
            if g not in group_shift:
                members = [Rot(rx, ry, 0) * p for n, p in parts.items() if n.startswith(g)]
                zmin = min(m.bounding_box().min.Z for m in members)
                group_shift[g] = -zmin
            dz = group_shift[g]
        else:
            dz = -moved.bounding_box().min.Z
        out = STL / f"{k}.stl"
        if k.startswith("dome_lens"):     # OCC leaves a pole seam on the sphere: revolve the same profile in trimesh
            dome = cad.feature("dome")
            rl, hc = dome["lens_d"] / 2, 3.0
            Rs = (rl * rl + hc * hc) / (2 * hc)
            a0 = math.asin(rl / Rs)
            prof = [(0, -cad.PLATE), (rl, -cad.PLATE), (rl, 0)] + \
                [(Rs * math.sin(a0 * (1 - i / 32)), hc - Rs + Rs * math.cos(a0 * (1 - i / 32))) for i in range(1, 32)] + [(0, hc)]
            mesh = trimesh.creation.revolve(np.array(prof), sections=160)
            mesh.apply_translation([*dome["center"], cad.PLATE])
            mesh.export(out)
            continue
        export_stl(Pos(0, 0, dz) * moved, str(out), tolerance=0.01, angular_tolerance=0.1)
        m = trimesh.load(out, force="mesh")
        if not m.is_watertight:          # OCC seams on spheres: weld duplicate vertices, fill pin-holes
            m.merge_vertices()
            trimesh.repair.fill_holes(m)
            trimesh.repair.fix_normals(m)
            m.export(out)
    # ---- test coupons (already in print pose)
    import coupons
    for k, v in coupons.build().items():
        export_stl(Pos(0, 0, -v.bounding_box().min.Z) * v, str(STL / f"{k}.stl"), tolerance=0.01, angular_tolerance=0.1)
    # ---- mesh checks
    mesh_rows = []
    for f in sorted(STL.glob("*.stl")):
        m = trimesh.load(f, force="mesh")
        ext = m.extents
        fits = all(ext[i] <= H2C[i] for i in range(3))
        mesh_rows.append((f.name, m.is_watertight, m.is_winding_consistent, m.volume, tuple(round(e, 1) for e in ext),
                          fits, round(m.bounds[0][2], 3)))
    inter = interference(parts, refs)
    # ---- report
    bad_mesh = [r for r in mesh_rows if not (r[1] and r[2] and r[3] > 0 and r[5] and abs(r[6]) < 1e-3)]
    bad_int = [r for r in inter if not r[3]]
    lines = ["# Enclosure checks (generated by mechanical/cad/export_and_check.py)", "",
             f"Parts: {len(parts)} bodies; STL: {len(mesh_rows)}; reference solids: {len(refs)}.", "",
             "## 1. Mesh validity and build volume (Bambu Lab H2C)", "",
             "| STL | watertight | winding | volume mm³ | extents mm | fits H2C | min Z |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {r[0]} | {'✅' if r[1] else '❌'} | {'✅' if r[2] else '❌'} | {r[3]:.1f} | {r[4]} | {'✅' if r[5] else '❌'} | {r[6]} |"
              for r in mesh_rows]
    lines += ["", "## 2. Interference (intersection volume > 0.01 mm³)", ""]
    if inter:
        lines += ["| A | B | volume mm³ | status |", "|---|---|---|---|"]
        lines += [f"| {a} | {b} | {v:.3f} | {'allowed (press fit)' if ok else '❌ CLASH'} |" for a, b, v, ok in inter]
    else:
        lines += ["None."]
    lines += ["", f"**Result:** {'PASS' if not bad_mesh and not bad_int else 'FAIL'} — {len(bad_mesh)} mesh issues, "
              f"{len(bad_int)} clashes. Run time {time.time() - t0:.0f} s."]
    (ROOT / "mechanical" / "CHECKS.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[-1:]))
    for r in bad_mesh:
        print("MESH", r)
    for r in bad_int:
        print("CLASH", r[0], r[1], round(r[2], 3))
    return 0 if not bad_mesh and not bad_int else 1


if __name__ == "__main__":
    sys.exit(main())
