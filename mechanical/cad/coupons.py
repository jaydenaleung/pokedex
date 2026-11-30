"""Test-print coupons — print these first (see print/PRINT_SETTINGS.md §Test prints).

All coupons lie flat in print pose already (Z = 0 on the plate).
"""
from build123d import Pos, Rot, Text, extrude

import pokedex_cad as cad

box, cyl = cad.box, cad.cyl


def tolerance():
    """Peg-in-hole gauge: Ø5 pegs vs holes at +0.1 / +0.2 / +0.3 / +0.4 mm diametral clearance; label = clearance."""
    plate = box(28, 9, 56, 18, 0, 3)
    pegs = box(28, 30, 56, 8, 0, 3)
    for i, c in enumerate((0.1, 0.2, 0.3, 0.4)):
        x = 7 + 14 * i
        plate -= cyl(x, 9, 5 + 2 * c, -1, 4)
        plate -= Pos(x, 3.0, 2.6) * extrude(Text(f"{c:.1f}", 3.0), amount=1)
        pegs += cyl(x, 30, 5, 3, 9)
    return plate + pegs   # one STL: snap pegs off and test each hole


def snap_clip():
    """Rear-shell hook + front-shell window, same section as the enclosure (1.6 wall, 0.8 hook, 1.6 window)."""
    wall = box(10, 2, 20, 4, 0, 1.6)                     # front-shell wall strip with a 6.4 x 1.6 window
    wall += box(10, 10, 20, 1.6, 0, 10)
    wall -= box(10, 10, 6.4, 4, 3.0 + 0.6, 3.0 + 2.2)
    lip = box(10, 22, 20, 1.0, 0, 9) + box(10, 22 - 0.9, 6, 0.8, 3.0 + 0.8, 3.0 + 2.0)   # lip + hook
    lip += box(10, 22, 24, 6, 0, 1.6)
    return wall + lip


def hinge():
    """10 mm knuckle pair: press-fit bore (6.0 - 0.05) and running bore (6.0 + 0.4) for the 6 mm tube."""
    a = Pos(8, 8, 5) * (cad.Cylinder(6, 10) - cad.Cylinder((6 - 0.05) / 2, 12))
    b = Pos(24, 8, 5) * (cad.Cylinder(6, 10) - cad.Cylinder((6 + 0.4) / 2, 12))
    return a + b


def ffc_slot():
    """Hinge entry slot / window widths for the 9.0 mm wide, 0.3 mm thick 16-pin FFC."""
    plate = box(25, 8, 50, 16, 0, 2)
    for i, (w, t) in enumerate(((9.2, 0.8), (9.4, 1.0), (9.6, 1.2))):
        x = 9 + 16 * i
        plate -= box(x, 8, w, t, -1, 3)
        plate -= Pos(x, 2.5, 1.6) * extrude(Text(f"{w}", 2.5), amount=1)
    return plate


def keycap_fit():
    """Cover inner-plate section with one 11 x 9 key hole and one 10 x 10 hole (+0.2 clearance)."""
    plate = box(16, 8, 32, 16, 0, 1.5)
    plate -= box(8, 8, 11 + 0.4, 9 + 0.4, -1, 2)
    plate -= box(24, 8, 10 + 0.4, 10 + 0.4, -1, 2)
    return plate


def build():
    return {"coupon_tolerance__any": tolerance(), "coupon_snap_clip__red": snap_clip(), "coupon_hinge__red": hinge(),
            "coupon_ffc_slot__any": ffc_slot(), "coupon_keycap_fit__red": keycap_fit()}
