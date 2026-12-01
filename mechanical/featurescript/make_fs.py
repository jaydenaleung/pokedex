"""Generate mechanical/featurescript/pokedex.fs from PCB_DIMENSIONS.json (one source of parameters).

The Onshape model mirrors the main solids of mechanical/cad/pokedex_cad.py (shells, cutouts, hinge
knuckles, cover shells, key caps). Push it to ONE Feature Studio in ONE Onshape document in a single
put_featurescript call, then add the "Pokédex enclosure" feature to a Part Studio (B1 API budget).
The build123d model remains the source for the STLs, mesh checks and interference checks.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = json.loads((ROOT / "PCB_DIMENSIONS.json").read_text())
FF = D["front_features"]
LIBV = 3132     # Onshape FeatureScript library version (from test_featurescript, 2026-11-30)

ops = []   # (kind, name, args...) in mm


def rect(name, cx, cy, w, h, z0, z1, sub=None):
    ops.append(("rect", name, cx - w / 2, cy - h / 2, w, h, z0, z1, sub))


def circ(name, cx, cy, d, z0, z1, sub=None):
    ops.append(("circ", name, cx, cy, d / 2, z0, z1, sub))


def polyx(name, pts, z0, z1, sub=None):
    ops.append(("poly", name, pts, z0, z1, sub))


CLR, WALL, PLATE = 0.2, 1.6, 1.6
ZS = D["envelope"]["z_stack_main"]
Z_TOP = -(ZS["front_plate"] + ZS["tft"] + ZS["spacer"])
Z_BOT = Z_TOP - ZS["pcb"]
Z_BACK = -D["envelope"]["main_body"]["d"]
OUT = [(0, 0), (100, 0), (100, 112), (76, 136), (0, 136)]
INN = [(1.6, 1.6), (98.4, 1.6), (98.4, 111.34), (75.34, 134.4), (1.6, 134.4)]

# ---- main front shell (red)
polyx("front_plate", OUT, -PLATE, 0)
polyx("front_wall", OUT, Z_BOT, -PLATE)
polyx("front_wall_hollow", INN, Z_BOT - 1, -PLATE, sub="front_wall")
bz = FF["bezel"]
rect("bezel_hole", *bz["center"], *bz["size"], -PLATE - 1, 1, sub="front_plate")
circ("dome_hole", *FF["dome"]["center"], FF["dome"]["ring_d"], -PLATE - 1, 1, sub="front_plate")
for i, c in enumerate(FF["lights_ryg"]["centers"]):
    circ(f"ryg_{i}", *c, 4 + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
circ("a_hole", *FF["a_button"]["center"], FF["a_button"]["d"] + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
for k in ("red", "blue"):
    p = FF["pills"][k]
    rect(f"pill_{k}_hole", *p["center"], p["size"][0] + 2 * CLR, p["size"][1] + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
gw = FF["green_window"]
rect("window_hole", *gw["center"], gw["size"][0] + 2 * CLR, gw["size"][1] + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
dp = FF["dpad"]
rect("dpad_h", *dp["center"], dp["size"] + 2 * CLR, 8 + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
rect("dpad_v", *dp["center"], 8 + 2 * CLR, dp["size"] + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
circ("lid_hole", *FF["lid_plunger"]["center"], FF["lid_plunger"]["d"] + 2 * CLR, -PLATE - 1, 1, sub="front_plate")
for h in D["mainboard"]["holes_npth"]:
    if h["use"] == "align":
        circ(f"standoff_{h['x']}_{h['y']}".replace(".", "p"), h["x"], h["y"], 4, Z_TOP, -PLATE)
# ---- bezel inlay (grey) and screen surround (black)
win = D["display"]["window"]
rect("bezel_inlay", *bz["center"], *bz["size"], -PLATE, 0)
rect("bezel_inlay_cut", *win["center"], win["size"][0] + 5, win["size"][1] + 5, -PLATE - 1, 1, sub="bezel_inlay")
rect("screen_surround", *win["center"], win["size"][0] + 5, win["size"][1] + 5, -PLATE, 0)
rect("screen_window", *win["center"], *win["size"], -PLATE - 1, 1, sub="screen_surround")
# ---- rear shell
polyx("rear_back", OUT, Z_BACK, Z_BACK + PLATE)
polyx("rear_wall", OUT, Z_BACK + PLATE, Z_BOT)
polyx("rear_wall_hollow", INN, Z_BACK, Z_BOT + 1, sub="rear_wall")
door = D["battery_bay"]["door"]
rect("door_opening", *door["center"], *door["size"], Z_BACK - 1, Z_BACK + PLATE + 0.01, sub="rear_back")
rect("battery_door", *door["center"], door["size"][0] - 2 * CLR, door["size"][1] - 2 * CLR, Z_BACK, Z_BACK + PLATE)
# ---- hinge knuckles (axis along Y at X = 106, Z = 0): modelled as extrusions on an XZ plane
H = D["envelope"]["hinge"]
for name, (y0, y1), bore in (("K1", (4, 34), 5.95), ("K2", (34.4, 60.6), 6.4), ("K3", (61, 79), 6.4), ("K4", (79.4, 108), 6.4)):
    ops.append(("knuckle", name, H["axis_x"], y0, y1, H["barrel_d"] / 2, bore / 2))
# ---- cover (open pose): X = 112 + Xc, Y = 4 + Yc
CO = [(112 + x, 4 + y) for x, y in [(0, 0), (88, 0), (88, 104), (16, 104), (0, 88)]]
CI = [(112 + x, 4 + y) for x, y in [(1.6, 1.6), (86.4, 1.6), (86.4, 102.4), (16.66, 102.4), (1.6, 87.34)]]
polyx("cover_inner_plate", CO, -1.5, 0)
polyx("cover_outer_back", CO, -7.5, -5.9)
polyx("cover_outer_wall", CO, -5.9, -3.8)
polyx("cover_outer_hollow", CI, -7.6, -3.7, sub="cover_outer_wall")
for c in D["cover"]["components"]:
    if c["kind"] == "switch":
        lab = c["label"]
        w, h = (11, 9) if lab.isdigit() else (10, 10) if lab in ("BACK", "OK") else (22, 7)
        rect(f"key_hole_{c['ref']}", 112 + c["x"], 4 + c["y"], w + 2 * CLR, h + 2 * CLR, -2.5, 1, sub="cover_inner_plate")
        rect(f"keycap_{c['ref']}", 112 + c["x"], 4 + c["y"], w, h, -1.5, 0.3)


def fs_num(v):
    return f"{v:.4f}"


body = []
for op in ops:
    kind, name = op[0], op[1]
    if kind == "rect":
        _, _, x, y, w, h, z0, z1, sub = op
        body.append(f'    pdxRect(context, id + "{name}", {fs_num(x)}, {fs_num(y)}, {fs_num(w)}, {fs_num(h)}, {fs_num(z0)}, {fs_num(z1)});')
    elif kind == "circ":
        _, _, x, y, r, z0, z1, sub = op
        body.append(f'    pdxCircle(context, id + "{name}", {fs_num(x)}, {fs_num(y)}, {fs_num(r)}, {fs_num(z0)}, {fs_num(z1)});')
    elif kind == "poly":
        _, _, pts, z0, z1, sub = op
        arr = ", ".join(f"vector({fs_num(px)}, {fs_num(py)})" for px, py in pts)
        body.append(f'    pdxPoly(context, id + "{name}", [{arr}], {fs_num(z0)}, {fs_num(z1)});')
    elif kind == "knuckle":
        _, _, ax, y0, y1, r, rb = op
        body.append(f'    pdxKnuckle(context, id + "{name}", {fs_num(ax)}, {fs_num(y0)}, {fs_num(y1)}, {fs_num(r)}, {fs_num(rb)});')
    sub = op[-1] if kind != "knuckle" else None
    if sub:
        body.append(f'    pdxSubtract(context, id + "{name}_sub", id + "{sub}", id + "{name}");')

FS = f'''FeatureScript {LIBV};
// Pokedex enclosure (rev C.2) - GENERATED by mechanical/featurescript/make_fs.py from PCB_DIMENSIONS.json.
// Do not edit by hand: change PCB_DIMENSIONS.json (or make_fs.py) and regenerate, then push once.
// Frame: main-body front face Z = 0, X right, Y up, Z toward the user; cover in its open pose.
import(path : "onshape/std/common.fs", version : "{LIBV}.0");

function zPlane(z is number) returns Plane
{{
    return plane(vector(0, 0, z) * millimeter, vector(0, 0, 1));
}}

function extrudeSketch(context is Context, id is Id, sk is Sketch, depth is number)
{{
    skSolve(sk);
    opExtrude(context, id + "ext", {{
            "entities" : qSketchRegion(id + "sk"),
            "direction" : vector(0, 0, 1),
            "endBound" : BoundingType.BLIND,
            "endDepth" : depth * millimeter
    }});
    opDeleteBodies(context, id + "del", {{ "entities" : qCreatedBy(id + "sk", EntityType.BODY) }});
}}

function pdxRect(context is Context, id is Id, x is number, y is number, w is number, h is number, z0 is number, z1 is number)
{{
    var sk = newSketchOnPlane(context, id + "sk", {{ "sketchPlane" : zPlane(z0) }});
    skRectangle(sk, "r", {{ "firstCorner" : vector(x, y) * millimeter, "secondCorner" : vector(x + w, y + h) * millimeter }});
    extrudeSketch(context, id, sk, z1 - z0);
}}

function pdxCircle(context is Context, id is Id, x is number, y is number, r is number, z0 is number, z1 is number)
{{
    var sk = newSketchOnPlane(context, id + "sk", {{ "sketchPlane" : zPlane(z0) }});
    skCircle(sk, "c", {{ "center" : vector(x, y) * millimeter, "radius" : r * millimeter }});
    extrudeSketch(context, id, sk, z1 - z0);
}}

function pdxPoly(context is Context, id is Id, pts is array, z0 is number, z1 is number)
{{
    var sk = newSketchOnPlane(context, id + "sk", {{ "sketchPlane" : zPlane(z0) }});
    var p = [];
    for (var v in pts)
        p = append(p, v * millimeter);
    p = append(p, pts[0] * millimeter);
    skPolyline(sk, "p", {{ "points" : p }});
    extrudeSketch(context, id, sk, z1 - z0);
}}

function pdxKnuckle(context is Context, id is Id, ax is number, y0 is number, y1 is number, r is number, rb is number)
{{
    // ring around the hinge axis (parallel to Y), sketched on a plane normal to Y
    var pl = plane(vector(0, y0, 0) * millimeter, vector(0, 1, 0), vector(1, 0, 0));
    var sk = newSketchOnPlane(context, id + "sk", {{ "sketchPlane" : pl }});
    skCircle(sk, "o", {{ "center" : vector(ax, 0) * millimeter, "radius" : r * millimeter }});
    skCircle(sk, "i", {{ "center" : vector(ax, 0) * millimeter, "radius" : rb * millimeter }});
    skSolve(sk);
    opExtrude(context, id + "ext", {{
            "entities" : qContainsPoint(qSketchRegion(id + "sk"), vector(ax + (r + rb) / 2, y0, 0) * millimeter),
            "direction" : vector(0, 1, 0),
            "endBound" : BoundingType.BLIND,
            "endDepth" : (y1 - y0) * millimeter
    }});
    opDeleteBodies(context, id + "del", {{ "entities" : qCreatedBy(id + "sk", EntityType.BODY) }});
}}

function pdxSubtract(context is Context, id is Id, target is Id, tool is Id)
{{
    opBoolean(context, id, {{
            "tools" : qBodyType(qCreatedBy(tool, EntityType.BODY), BodyType.SOLID),
            "targets" : qBodyType(qCreatedBy(target, EntityType.BODY), BodyType.SOLID),
            "operationType" : BooleanOperationType.SUBTRACTION
    }});
}}

annotation {{ "Feature Type Name" : "Pokedex enclosure" }}
export const pokedexEnclosure = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {{
    }}
    {{
{chr(10).join(body)}
    }}, {{}});
'''
(pathlib.Path(__file__).parent / "pokedex.fs").write_text(FS, encoding="utf-8")
print("pokedex.fs:", len(ops), "operations,", len(FS.splitlines()), "lines")
