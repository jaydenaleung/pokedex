"""Pokédex enclosure — parametric build123d model driven by PCB_DIMENSIONS.json (rev C.2).

Global frame = PROJECT_SPEC §5: main-body front face at Z = 0, X right, Y up, Z toward the user.
Cover modelled in its OPEN pose (rotated 180° about the hinge axis X = 106, Z = 0):
    X = 112 + Xc,  Y = 4 + Yc,  inner face at Z = 0, outer face at Z = -7.5.
All clearances 0.2 mm (CLR). Mirrors mechanical/featurescript/pokedex.fs (same parameters).

Run:  python mechanical/cad/pokedex_cad.py      -> mechanical/step/*.step, print/stl/*.stl, checks
"""
import json
import math
import pathlib
import sys

from build123d import (Box, Cylinder, Part, Polygon, Pos, Rot, Sphere, Text, export_step, export_stl, extrude,
                       offset)

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIM = json.loads((ROOT / "PCB_DIMENSIONS.json").read_text())
CLR = 0.2            # mating clearance
WALL = 1.6
PLATE = 1.6
E = DIM["envelope"]
ZS = E["z_stack_main"]
Z_PCB_TOP = -(ZS["front_plate"] + ZS["tft"] + ZS["spacer"])          # -7.5
Z_PCB_BOT = Z_PCB_TOP - ZS["pcb"]                                      # -9.1
Z_BACK = -E["main_body"]["d"]                                          # -27
AXIS_X, AXIS_Z = E["hinge"]["axis_x"], 0.0
BARREL_R = E["hinge"]["barrel_d"] / 2
TUBE = E["hinge"]["tube_od"]
COVER_Z = -E["cover"]["d"]                                             # -7.5


# ------------------------------------------------------------------ small helpers
def poly(pts):
    return Polygon(*pts, align=None)


def rounded(pts, r):
    """Convex-corner rounding of a polygon face (offset in, offset out)."""
    return offset(offset(poly(pts), -r), r)


def prism(face, z0, z1):
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


def cyl(x, y, d, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def box(cx, cy, w, h, z0, z1):
    return Pos(cx, cy, (z0 + z1) / 2) * Box(w, h, z1 - z0)


def slot3d(cx, cy, w, h, z0, z1):
    """Stadium slot (w along X, h along Y) as a solid."""
    if w >= h:
        d = w - h
        return box(cx, cy, d, h, z0, z1) + cyl(cx - d / 2, cy, h, z0, z1) + cyl(cx + d / 2, cy, h, z0, z1)
    d = h - w
    return box(cx, cy, w, d, z0, z1) + cyl(cx, cy - d / 2, w, z0, z1) + cyl(cx, cy + d / 2, w, z0, z1)


def rrect2d(cx, cy, w, h, r):
    return Pos(cx, cy) * rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r)


def cross2d(cx, cy, span, arm):
    a = box(cx, cy, span, arm, 0, 1) + box(cx, cy, arm, span, 0, 1)
    return a


# ------------------------------------------------------------------ main body
MAIN_OUTLINE = [(0, 0), (100, 0), (100, 112), (76, 136), (0, 136)]


def main_outline_face():
    return rounded(MAIN_OUTLINE, 3)


def feature(name):
    return DIM["front_features"][name]


def main_front_bodies():
    """Front shell, printed face-down as ONE multi-colour object: red shell + inlays."""
    out = main_outline_face()
    inner = offset(out, -WALL)
    shell = prism(out, -PLATE, 0) + (prism(out, Z_PCB_BOT, -PLATE) - prism(inner, Z_PCB_BOT - 1, -PLATE))
    bz = feature("bezel")
    bezel2d = rrect2d(*bz["center"], *bz["size"], 6)
    win = DIM["display"]["window"]
    win2d = rrect2d(*win["center"], *win["size"], 1.0)
    surround2d = rrect2d(*win["center"], win["size"][0] + 5, win["size"][1] + 5, 2.5)
    dome = feature("dome")
    # --- through openings in the red plate
    cuts = prism(bezel2d, -PLATE - 1, 1)                                         # filled by grey inlay
    cuts += cyl(*dome["center"], dome["ring_d"], -PLATE - 1, 1)                   # filled by silver ring
    for c in feature("lights_ryg")["centers"]:
        cuts += cyl(*c, 4 + 2 * CLR, -PLATE - 1, 1)
    a = feature("a_button")
    cuts += cyl(*a["center"], a["d"] + 2 * CLR, -PLATE - 1, 1)
    for k in ("red", "blue"):
        p = feature("pills")[k]
        cuts += slot3d(*p["center"], p["size"][0] + 2 * CLR, p["size"][1] + 2 * CLR, -PLATE - 1, 1)
    gw = feature("green_window")
    cuts += prism(rrect2d(*gw["center"], gw["size"][0] + 2 * CLR, gw["size"][1] + 2 * CLR, 1), -PLATE - 1, 1)
    dp = feature("dpad")
    cuts += box(*dp["center"], dp["size"] + 2 * CLR, 8 + 2 * CLR, -PLATE - 1, 1)
    cuts += box(*dp["center"], 8 + 2 * CLR, dp["size"] + 2 * CLR, -PLATE - 1, 1)
    lid = feature("lid_plunger")
    cuts += cyl(*lid["center"], lid["d"] + 2 * CLR, -PLATE - 1, 1)
    # USB-C slot in the left wall
    u = feature("usb_c_slot")
    zc = Z_PCB_TOP + u["z_center"]
    cuts += box(0.8, u["y"], 4, u["size"][0], zc - u["size"][1] / 2, zc + u["size"][1] / 2)
    # decorative shoulder groove (0.5 deep) between the top band and the body
    cuts += box(48, 111, 90, 0.8, -0.5, 1)
    red = shell - cuts
    # --- inside features (printed upward from the plate back)
    # TFT pocket ribs (+CLR), open on the FPC side (+X, the panel's tail folds under on the right)
    tx, ty = DIM["display"]["center"]
    tw, th, _ = DIM["display"]["module"]
    zr0, zr1 = -PLATE - ZS["tft"], -PLATE
    ribs = (box(tx, ty + th / 2 + CLR + 0.6, tw + 2.4, 1.2, zr0, zr1) + box(tx, ty - th / 2 - CLR - 0.6, tw + 2.4, 1.2, zr0, zr1)
            + box(tx - tw / 2 - CLR - 0.6, ty, 1.2, th + 2.4, zr0, zr1))
    # retention ledges under the TFT edge (0.6 overhang, bridges in print) on the two long sides
    for sx in (-20, 20):
        for sy in (1, -1):
            ribs += box(tx + sx, ty + sy * (th / 2 + CLR - 0.3), 6, 1.8, zr0 - 0.6, zr0)
    ribs -= box(16.5, ty - th / 2, 9, 4, zr0 - 1, zr1 + 0.1)                    # MENU cap flange corner
    ribs -= box(74, ty - th / 2, 17, 4, zr0 - 1, zr1 + 0.1)                      # speaker below
    for c in feature("red_dots")["centers"]:
        ribs -= box(c[0], ty + th / 2, 3.4, 4, zr0 - 1, zr1 + 0.1)                 # red-dot light pipes
    red += ribs
    # PCB standoffs + alignment pins (into the NPTH align holes)
    for h in DIM["mainboard"]["holes_npth"]:
        if h["use"] == "align":
            red += cyl(h["x"], h["y"], 4, Z_PCB_TOP, -PLATE) + cyl(h["x"], h["y"], h["d"] - 2 * CLR, Z_PCB_BOT - 0.4, Z_PCB_TOP)
    # speaker locating ring
    sp = DIM["speaker"]
    ring = cyl(*sp["center"], sp["d"] + 2 * CLR + 2.4, -PLATE - 1.2, -PLATE) - cyl(*sp["center"], sp["d"] + 2 * CLR, -5, 0)
    red += ring - box(sp["center"][0], ty - th / 2 + 5, 30, 10.4, -10, 0)
    # magnet bosses with pockets open to the back (press in after printing)
    for m in DIM["magnets"]["main"]:
        red += cyl(*m, 8.4, -PLATE - 1.4, -PLATE)
        red -= cyl(*m, 6 + 2 * CLR / 2 + 0.1, -PLATE - 1.5, -0.9)
    # snap-clip windows (rear-shell hooks engage these)
    for (x, y) in DIM["snap_clips"]["main_edges"]:
        if x <= 3:
            red -= box(0.8, y, 4, 6.4, Z_PCB_BOT + 0.6, Z_PCB_BOT + 2.2)
        elif x >= 97:
            red -= box(99.2, y, 4, 6.4, Z_PCB_BOT + 0.6, Z_PCB_BOT + 2.2)
        elif y <= 10:
            red -= box(x, 0.8, 6.4, 4, Z_PCB_BOT + 0.6, Z_PCB_BOT + 2.2)
        else:
            red -= box(x, 135.2 - 0.0, 6.4, 4, Z_PCB_BOT + 0.6, Z_PCB_BOT + 2.2)
    # hinge-bracket tab slots in the right wall bottom edge (open toward the rear shell)
    for y in HINGE_TAB_Y:
        red -= box(99.2, y, 3.2, 6.0 + 2 * CLR, Z_PCB_BOT - 1, Z_PCB_BOT + 3.0 + CLR)

    # --- inlays (separate colour bodies, same object)
    grey = prism(bezel2d, -PLATE, 0) - prism(surround2d, -PLATE - 1, 1)
    m = feature("menu_button")
    grey -= cyl(*m["center"], m["d"] + 2 * CLR, -PLATE - 1, 1)
    for c in feature("red_dots")["centers"]:
        grey -= cyl(*c, 2 + 2 * CLR, -PLATE - 1, 1)
    g = feature("speaker_grille")
    for k in range(g["slots"]):
        grey -= slot3d(g["center"][0] - 4 + 2 * k, g["center"][1], 1.0, g["size"][1], -PLATE - 1, 1)
    black = prism(surround2d, -PLATE, 0) - prism(win2d, -PLATE - 1, 1)
    # flush with the face: the front object prints face-down, nothing may stand proud of Z = 0
    silver = cyl(*dome["center"], dome["ring_d"], -PLATE, 0) - cyl(*dome["center"], dome["lens_d"] + 2 * CLR, -PLATE - 1, 1)
    return {"red": red, "lightgrey_bezel": grey, "black_surround": black, "silver_ring": silver}


HINGE_TAB_Y = [12, 26, 48]


def main_rear_body():
    out = main_outline_face()
    inner = offset(out, -WALL)
    lip_out = offset(out, -WALL - CLR)
    lip_in = offset(out, -WALL - CLR - 1.0)
    rear = prism(out, Z_BACK, Z_BACK + PLATE) + (prism(out, Z_BACK + PLATE, Z_PCB_BOT) - prism(inner, Z_BACK, Z_PCB_BOT + 1))
    # lip rising into the front shell (locates the shells, carries the snap hooks)
    lip = prism(lip_out, Z_PCB_BOT, Z_PCB_BOT + 2.6) - prism(lip_in, Z_PCB_BOT - 1, Z_PCB_BOT + 3)
    u = feature("usb_c_slot")
    lip -= box(2.5, u["y"], 6, 12, Z_PCB_BOT - 1, Z_PCB_BOT + 4)                 # USB-C body
    for y in HINGE_TAB_Y:
        lip -= box(98, y, 4, 6.0 + 4 * CLR, Z_PCB_BOT - 1, Z_PCB_BOT + 4)          # hinge bracket tabs
    rear += lip
    # battery bay: door opening + holder pocket ribs
    bb = DIM["battery_bay"]
    door = bb["door"]
    rear -= box(door["center"][0], door["center"][1], door["size"][0], door["size"][1], Z_BACK - 1, Z_BACK + PLATE + 0.01)
    hw, hh, hd = bb["outer"]
    cx, cy = bb["center"]
    # holder pocket ribs stand on the back plate just outside the door opening
    dw, dh = door["size"]
    for dx in (-(dw / 2 + 1.0), dw / 2 + 1.0):
        rear += box(cx + dx, cy, 1.6, dh, Z_BACK + PLATE, Z_BACK + PLATE + 6)
    rear += box(cx - 16, cy + dh / 2 + 3.0, 26, 1.6, Z_BACK + PLATE, Z_BACK + PLATE + 6)   # top rib, left of the latch
    # PCB support posts from behind (outside the battery holder)
    for (x, y) in [(8, 100), (92, 100), (50, 104), (8, 72), (92, 80)]:
        rear += cyl(x, y, 4, Z_BACK + PLATE, Z_PCB_BOT - CLR)
    # snap hooks on the lip (engage the front-shell windows)
    for (x, y) in DIM["snap_clips"]["main_edges"]:
        if x <= 3:
            rear += box(1.6 + CLR + 0.5 - 0.4, y, 0.8, 6, Z_PCB_BOT + 0.8, Z_PCB_BOT + 2.0)
        elif x >= 97:
            rear += box(100 - 1.6 - CLR - 0.5 + 0.4, y, 0.8, 6, Z_PCB_BOT + 0.8, Z_PCB_BOT + 2.0)
        elif y <= 10:
            rear += box(x, 1.6 + CLR + 0.5 - 0.4, 6, 0.8, Z_PCB_BOT + 0.8, Z_PCB_BOT + 2.0)
        else:
            rear += box(x, 136 - 1.6 - CLR - 0.5 + 0.4, 6, 0.8, Z_PCB_BOT + 0.8, Z_PCB_BOT + 2.0)
    # exterior relief: two shallow grooves on the back
    rear -= box(50, 118, 80, 0.8, Z_BACK - 1, Z_BACK + 0.4)
    return rear


def battery_door():
    d = DIM["battery_bay"]["door"]
    cx, cy = d["center"]
    w, h = d["size"][0] - 2 * CLR, d["size"][1] - 2 * CLR
    zin = Z_BACK + PLATE + CLR                                   # inner face of the back plate (+gap)
    door = box(cx, cy, w, h, Z_BACK, Z_BACK + PLATE)
    door += box(cx, cy - h / 2 + 1.0, w - 14, 2.0, Z_BACK + PLATE - 0.01, zin + 0.8)       # tongue riser
    door += box(cx, cy - h / 2 - 1.6, w - 14, 3.2, zin, zin + 0.8)                         # tongue under the edge
    # latch: cantilever arm rising from the plate, hook reaching over the opposite edge
    door += box(cx, cy + h / 2 - 1.0, 14, 1.2, Z_BACK + PLATE - 0.01, zin + 0.8)          # flexing arm
    door += box(cx, cy + h / 2 + 0.2, 14, 3.2, zin, zin + 0.8)                              # hook over the edge
    door -= box(cx, cy - h / 2 + 6, 20, 1.0, Z_BACK - 1, Z_BACK + 0.4)                     # finger grip
    return door


# ------------------------------------------------------------------ hinge
K_MAIN = [(4, 34), (61, 79)]
K_COVER = [(34.4, 60.6), (79.4, 108)]
CAVITY = (65.3, 74.7)


def knuckle(y0, y1, bore):
    return Pos(AXIS_X, (y0 + y1) / 2, AXIS_Z) * Rot(90, 0, 0) * (Cylinder(BARREL_R, y1 - y0) - Cylinder(bore / 2, y1 - y0 + 2))


def hinge_main():
    """K1 (axle press-fit) + K3 (clock-spring cavity) + bracket strip with tabs into the main shell."""
    k1 = knuckle(*K_MAIN[0], TUBE - 0.05)            # press fit + drop of CA glue
    k3 = knuckle(*K_MAIN[1], TUBE + 2 * CLR)
    # cavity Ø10 for the 1.25-turn FFC coil
    cav = Pos(AXIS_X, sum(CAVITY) / 2, AXIS_Z) * Rot(90, 0, 0) * Cylinder(5.0, CAVITY[1] - CAVITY[0])
    k3 -= cav
    # entry slot toward the mainboard (angle -100°) and exit window toward the cover (-45°..175°)
    ent = Pos(AXIS_X + 5.5 * math.cos(math.radians(-100)), sum(CAVITY) / 2, 5.5 * math.sin(math.radians(-100))) * \
        Rot(0, 10, 0) * Box(1.0, CAVITY[1] - CAVITY[0], 3.0)
    k3 -= ent
    for a in range(-45, 176, 5):
        k3 -= Pos(AXIS_X + 5.6 * math.cos(math.radians(a)), sum(CAVITY) / 2, 5.6 * math.sin(math.radians(a))) * \
            Rot(0, -a, 0) * Box(2.0, CAVITY[1] - CAVITY[0], 1.4)
    sx, sw = (100 + AXIS_X) / 2 + 0.6, AXIS_X - 100 - 1.2
    strip = box(sx, (K_MAIN[0][0] + 64) / 2, sw, 64 - K_MAIN[0][0], Z_PCB_BOT, -BARREL_R - 0.6)
    strip += box(sx, sum(K_MAIN[0]) / 2, sw, K_MAIN[0][1] - K_MAIN[0][0], Z_PCB_BOT, -BARREL_R + 1.0)
    strip += box(sx, (K_MAIN[1][0] + 64) / 2, sw, 64 - K_MAIN[1][0], Z_PCB_BOT, -BARREL_R + 1.0)
    tabs = sum((box(99.2, y, 3.0, 6.0, Z_PCB_BOT, Z_PCB_BOT + 3.0) for y in HINGE_TAB_Y), Part())
    return k1 + k3 + strip + tabs


def hinge_cover_web(grow=0.0):
    web = Part()
    for y0, y1 in K_COVER:
        web += box(AXIS_X + BARREL_R + 1.0, (y0 + y1) / 2, 4.0 + 2 * grow, y1 - y0 + 2 * grow, COVER_Z + 0.4 - grow, -1.0 + grow)
    return web


def hinge_cover():
    """K2 + K4 joined by a web along the cover hinge edge (open pose)."""
    parts = Part()
    for y0, y1 in K_COVER:
        parts += knuckle(y0, y1, TUBE + 2 * CLR)
        parts += box(AXIS_X + BARREL_R + 1.0, (y0 + y1) / 2, 4.0, y1 - y0, COVER_Z + 0.4, -1.0)
    return parts


# ------------------------------------------------------------------ cover
def C(xc, yc):
    return (112 + xc, 4 + yc)


COVER_OUTLINE_C = [(0, 0), (88, 0), (88, 104), (16, 104), (0, 88)]


def cover_face(inset=0.0):
    f = rounded([C(*p) for p in COVER_OUTLINE_C], 3)
    return offset(f, -inset) if inset else f


CZ = E["z_stack_cover"]
CZ_INNER = -CZ["inner_plate"]                         # -1.5
CZ_PCB_TOP = CZ_INNER - CZ["caps"] - CZ["switch"]      # -3.8
CZ_PCB_BOT = CZ_PCB_TOP - CZ["pcb"]                    # -5.4


def cover_keys():
    """(ref, kind, x, y) in global coords."""
    keys = []
    for c in DIM["cover"]["components"]:
        if c["kind"] == "switch":
            keys.append((c["ref"], c["label"], *C(c["x"], c["y"])))
    return keys


def key_shape(label):
    if label.isdigit():
        return ("blue", 11, 9)
    if label in ("BACK", "OK"):
        return ("white", 10, 10)
    return ("black", 22, 7)


def cover_inner_bodies():
    f = cover_face()
    plate = prism(f, CZ_INNER, 0)
    # decorative black screen panel inlay (cover coords (46, 86), 64 x 20)
    scr = rrect2d(*C(46, 86), 64, 20, 2)
    cuts = prism(scr, CZ_INNER - 1, 1)
    for ref, label, x, y in cover_keys():
        _, w, h = key_shape(label)
        cuts += prism(rrect2d(x, y, w + 2 * CLR, h + 2 * CLR, 1.2), CZ_INNER - 1, 1)
    led = next(c for c in DIM["cover"]["components"] if c["kind"] == "led")
    cuts += cyl(*C(led["x"], led["y"]), 5 + 2 * CLR, CZ_INNER - 1, 1)
    red = plate - cuts
    # standoffs + pins into the cover board align holes
    for h in DIM["cover"]["holes_npth"]:
        hx, hy = C(h["x"], h["y"])
        red += cyl(hx, hy, 5, CZ_PCB_TOP, CZ_INNER) + cyl(hx, hy, h["d"] - 2 * CLR, CZ_PCB_BOT - 0.4, CZ_PCB_TOP)
    # perimeter skirt (meets the outer shell) + snap windows
    red += prism(cover_face(), CZ_PCB_TOP + 0.2, CZ_INNER) - prism(cover_face(1.2), CZ_PCB_TOP, CZ_INNER + 0.1)
    for (xc, yc) in [(44, 0), (44, 104), (88, 52)]:
        x, y = C(xc, yc)
        red -= box(x, y, 6.4 if yc in (0, 104) else 3, 3 if yc in (0, 104) else 6.4, CZ_PCB_TOP + 0.4, CZ_PCB_TOP + 1.4)
    # magnet bosses (pockets open toward the back of the plate)
    for m in DIM["magnets"]["cover"]:
        x, y = C(*m)
        red += cyl(x, y, 8.0, CZ_INNER - 1.4, CZ_INNER)
        red -= cyl(x, y, 6.3, CZ_INNER - 1.5, -0.9)
    # lid nub that presses the main-body plunger when closed (main (92,100) -> cover (8, 96))
    red -= hinge_cover_web(CLR)
    black = prism(scr, CZ_INNER, 0)
    return {"red": red, "black_screen": black}


def cover_outer():
    f = cover_face()
    shell = prism(f, COVER_Z, COVER_Z + 1.6) + (prism(f, COVER_Z + 1.6, CZ_PCB_TOP) - prism(cover_face(1.6), COVER_Z, CZ_PCB_TOP + 1))
    # FFC entry at the hinge edge: cover coords Y 61.5..70.5
    y0, y1 = 4 + 61.3, 4 + 70.7
    shell -= box(112 + 0.8, (y0 + y1) / 2, 4, y1 - y0, CZ_PCB_BOT - 1.0, CZ_PCB_TOP)
    # clips (hooks pointing +Z into the inner-plate skirt windows)
    for (xc, yc) in [(44, 0), (44, 104), (88, 52)]:
        x, y = C(xc, yc)
        dx = 0 if yc in (0, 104) else -1.6 - 0.5
        dy = 1.6 + 0.5 if yc == 0 else -1.6 - 0.5 if yc == 104 else 0
        shell += box(x + dx, y + dy, 6 if yc in (0, 104) else 0.8, 0.8 if yc in (0, 104) else 6, CZ_PCB_TOP - 0.2, CZ_PCB_TOP + 1.2)
    # board support posts
    for (xc, yc) in [(10, 30), (78, 70), (45, 25), (45, 75)]:
        x, y = C(xc, yc)
        shell += cyl(x, y, 4, COVER_Z + 1.6, CZ_PCB_BOT - CLR)
    # exterior relief lines (anime cover detailing) + small dot
    shell -= box(*C(44, 20), 70, 0.8, COVER_Z - 1, COVER_Z + 0.4)
    shell -= cyl(*C(74, 23), 3, COVER_Z - 1, COVER_Z + 0.5)
    shell -= hinge_cover_web(CLR)
    return shell


# ------------------------------------------------------------------ caps, buttons, light guides
def cap(x, y, w, h, top_z, flange_z, travel_gap, round_=False, nub_z=None, stadium=False):
    """Key cap: visible part through the plate, flange under it, nub down to the switch actuator.
    nub_z = Z of the nub tip (actuator top + gap). The flange thins down when the stack is tight."""
    nz = nub_z if nub_z is not None else flange_z - 0.8 - travel_gap
    ft = max(0.4, min(0.8, flange_z - nz - 0.3))
    if round_:
        body = cyl(x, y, w, flange_z, top_z) + cyl(x, y, w + 1.6, flange_z - ft, flange_z)
    elif stadium:
        body = slot3d(x, y, w, h, flange_z, top_z) + slot3d(x, y, w + 1.6, h + 1.6, flange_z - ft, flange_z)
    else:
        body = prism(rrect2d(x, y, w, h, 1.0), flange_z, top_z) + prism(rrect2d(x, y, w + 1.6, h + 1.6, 1.4), flange_z - ft, flange_z)
    if flange_z - ft - nz > 0.05:
        body += cyl(x, y, 2.4, nz, flange_z - ft)
    return body


def main_buttons():
    sw = {c["ref"]: c for c in DIM["mainboard"]["components"] if c["kind"] == "switch"}
    act_top = Z_PCB_TOP + 1.5          # switch actuator top
    out = {}
    a = feature("a_button")
    out["a_button__black"] = cap(*a["center"], a["d"], a["d"], 0.6, -PLATE, 0.1, True, act_top + 0.1)
    for k, ref in (("red", "SW6"), ("blue", "SW7")):
        p = feature("pills")[k]
        out[f"pill_{k}__{k}"] = cap(*p["center"], *p["size"], 0.4, -PLATE, 0.1, nub_z=act_top + 0.1, stadium=True)
    m = feature("menu_button")
    mb = cap(*m["center"], m["d"], m["d"], 0.4, -PLATE, 0.1, True, act_top + 0.1)
    tft_y0 = DIM["display"]["center"][1] - DIM["display"]["module"][1] / 2
    out["menu_button__red"] = mb - box(m["center"][0], tft_y0 + 5 - 0.2, 20, 10, -PLATE - 3, -PLATE)
    # D-pad: cross with a centre pivot resting on the PCB and four nubs over SW1..SW4
    dp = feature("dpad")
    cx, cy = dp["center"]
    d = box(cx, cy, dp["size"], 8, -PLATE, 0.8) + box(cx, cy, 8, dp["size"], -PLATE, 0.8)
    d += box(cx, cy, dp["size"] + 2.4, 10.4, -PLATE - 0.8, -PLATE) + box(cx, cy, 10.4, dp["size"] + 2.4, -PLATE - 0.8, -PLATE)
    d -= cyl(cx, cy, 6, 0.4, 1)                     # centre dish
    d += cyl(cx, cy, 3, Z_PCB_TOP + 0.05, -PLATE - 0.8)   # pivot on the bare PCB at the D-pad centre
    for ref in ("SW1", "SW2", "SW3", "SW4"):
        s = sw[ref]
        d += cyl(s["x"], s["y"], 2.4, act_top + 0.1, -PLATE - 0.8)
    out["dpad__black"] = d
    # lid plunger: pin with flange, protrudes 0.35 above the face
    lid = feature("lid_plunger")
    out["lid_plunger__black"] = cyl(*lid["center"], lid["d"], -PLATE, 0.35) + cyl(*lid["center"], lid["d"] + 2, -PLATE - 0.8, -PLATE) \
        + cyl(*lid["center"], 2.0, act_top + 0.1, -PLATE - 0.8)
    return out


def light_guides():
    out = {}
    leds = {c["ref"]: c for c in DIM["mainboard"]["components"] if c["kind"] == "led"}
    led_top = Z_PCB_TOP + 1.3    # tallest neighbour (0805 / 0603 passives); +0.2 gap below the guide
    # R / Y / G: L-shaped 4 x 4 bars from the LED at the board top edge to the band light
    for (ref, col), c in zip((("D4", "red"), ("D5", "yellow"), ("D6", "green")), feature("lights_ryg")["centers"]):
        x, y = c
        ly = leds[ref]["y"]
        g = box(x, ly, 3.6, 3.6, led_top + 0.2, -PLATE - 0.4)                          # riser over the LED
        g += box(x, (ly + y) / 2, 3.6, y - ly + 3.6, -PLATE - 3.6 - 0.4, -PLATE - 0.4)   # run along Y behind the plate
        g += cyl(x, y, 4, -PLATE - 0.4, 0.6)                                          # lens through the plate
        out[f"light_{col}__translucent_{col}"] = g
    # red dots: straight Ø2 pins down to D7 / D8
    dots = Part()
    for ref, c in zip(("D7", "D8"), feature("red_dots")["centers"]):
        dots += cyl(c[0], c[1], 2, -PLATE - 0.2, 0.3) + cyl(leds[ref]["x"], leds[ref]["y"], 2, led_top + 0.2, -PLATE - 0.2) \
            + box((c[0] + leds[ref]["x"]) / 2, (c[1] + leds[ref]["y"]) / 2, 2, abs(c[1] - leds[ref]["y"]) + 2, -PLATE - 1.2, -PLATE - 0.2)
    out["red_dots__translucent_red"] = dots
    # green window: diffuser block from the LEDs up through the plate
    gw = feature("green_window")
    out["green_window__translucent_green"] = prism(rrect2d(*gw["center"], *gw["size"], 1), -PLATE, 0.2) + \
        box(*gw["center"], gw["size"][0] - 4, gw["size"][1] - 3, led_top + 0.2, -PLATE)
    # dome: lens (flat back, printed flat-side down) + light guide from D2/D3 to under the lens
    dome = feature("dome")
    dx, dy = dome["center"]
    hcap, rl = 3.0, dome["lens_d"] / 2
    R = (rl * rl + hcap * hcap) / (2 * hcap)
    lens = (Pos(dx, dy, hcap - R) * Sphere(R)) & cyl(dx, dy, dome["lens_d"], -PLATE, hcap + 0.1)
    out["dome_lens__translucent_blue"] = lens
    d2, d3 = leds["D2"], leds["D3"]
    guide = box((d2["x"] + d3["x"]) / 2, (d2["y"] + dy) / 2 + 2, 12, dy - d2["y"] + 8, -PLATE - 4.4, -PLATE - 0.2)
    if -PLATE - 4.4 - (led_top + 0.2) > 0.1:   # riser only if the run sits higher than the LED gap
        guide += box((d2["x"] + d3["x"]) / 2, d2["y"], 10, 3.6, led_top + 0.2, -PLATE - 4.4)
    out["dome_lightguide__translucent_blue"] = guide
    # cover yellow light
    led = next(c for c in DIM["cover"]["components"] if c["kind"] == "led")
    lx, ly = C(led["x"], led["y"])
    out["cover_light__translucent_yellow"] = cyl(lx, ly, 5, CZ_INNER, 0.4) + cyl(lx, ly, 6.6, CZ_INNER - 0.8, CZ_INNER) + \
        cyl(lx, ly, 3, CZ_PCB_TOP + 1.0, CZ_INNER - 0.8)
    return out


def cover_caps():
    out = {}
    act_top = CZ_PCB_TOP + 1.5
    for ref, label, x, y in cover_keys():
        col, w, h = key_shape(label)
        c = cap(x, y, w, h, 0.3, CZ_INNER, 0.1, nub_z=act_top + 0.1)
        if label.isdigit():   # engraved legend (no paint)
            c -= Pos(x, y, 0.3 - 0.4) * extrude(Text(label, 6.0), amount=1.0)
            out[f"keycap_{label}__blue"] = c
        elif label in ("BACK", "OK"):
            out[f"keycap_{label.lower()}__white"] = c
        else:
            out[f"keycap_{label.lower()}__black"] = c
    return out


# ------------------------------------------------------------------ assembly
def build():
    parts = {}
    for k, v in main_front_bodies().items():
        parts[f"main_front__{k}"] = v
    parts["main_rear__red"] = main_rear_body()
    parts["battery_door__red"] = battery_door()
    parts["hinge_main__red"] = hinge_main()
    parts["hinge_cover__red"] = hinge_cover()
    for k, v in cover_inner_bodies().items():
        parts[f"cover_inner__{k}"] = v
    parts["cover_outer__red"] = cover_outer()
    parts.update(main_buttons())
    parts.update(light_guides())
    parts.update(cover_caps())
    return parts


if __name__ == "__main__":
    import time
    t = time.time()
    P = build()
    for k, v in P.items():
        print(f"{k:42s} vol {v.volume:9.1f} mm3")
    print(f"{len(P)} bodies in {time.time() - t:.0f} s")
