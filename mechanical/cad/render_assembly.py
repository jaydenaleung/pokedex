"""Render the full assembly (printed parts + boards, display, holder, axle) to PNG with matplotlib.

Views: open device, cover hidden (screen visible), and front shells hidden (display, boards inside).
Output: mechanical/renders/assembly.png
"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
import numpy as np                                    # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pokedex_cad as cad          # noqa: E402
import export_and_check as chk     # noqa: E402

COLORS = {"red": "#c8202e", "black": "#2a2a2a", "black_screen": "#202020", "black_surround": "#1c1c1c",
          "lightgrey_bezel": "#c9c9c9", "silver_ring": "#b5b5b8", "translucent_blue": "#3d7fe0",
          "translucent_yellow": "#f2c230", "translucent_green": "#3fbf5a", "translucent_red": "#e8443a",
          "blue": "#2f62d0", "white": "#eeeeee", "any": "#888888"}
REF_COLORS = {"PCB_main": "#1d6b3a", "PCB_cover": "#1d6b3a", "TFT": "#151a22", "AA_holder": "#303030",
              "axle_tube": "#c0c0c4", "speaker": "#3a3a3a"}


def color_of(name):
    if "__" in name:
        return COLORS.get(name.split("__", 1)[1], "#888888")
    if name in REF_COLORS:
        return REF_COLORS[name]
    return "#5a5a5a"   # components on the boards


def mesh(shape, tol=0.35):
    verts, tris = shape.tessellate(tol, 0.6)
    v = np.array([[p.X, p.Y, p.Z] for p in verts])
    return v, np.array(tris, dtype=int)


def draw(ax, items, elev, azim, title):
    light = np.array([0.35, -0.45, 0.82])
    light /= np.linalg.norm(light)
    polys, cols = [], []
    allv = []
    for name, shape in items:
        try:
            v, t = mesh(shape)
        except Exception:
            continue
        if not len(t):
            continue
        tri = v[t]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.38 + 0.62 * np.abs(n @ light)
        base = np.array(matplotlib.colors.to_rgb(color_of(name)))
        c = np.clip(base[None, :] * shade[:, None], 0, 1)
        polys.append(tri)
        cols.append(c)
        allv.append(v)
    P = np.concatenate(polys)
    C = np.concatenate(cols)
    pc = Poly3DCollection(P, facecolors=C, edgecolors="none", linewidths=0)
    ax.add_collection3d(pc)
    V = np.concatenate(allv)
    lo, hi = V.min(0), V.max(0)
    ctr, span = (lo + hi) / 2, (hi - lo).max() / 2 * 0.72
    ax.set_xlim(ctr[0] - span, ctr[0] + span)
    ax.set_ylim(ctr[1] - span, ctr[1] + span)
    ax.set_zlim(ctr[2] - span, ctr[2] + span)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim, vertical_axis="y")
    ax.set_proj_type("ortho")
    ax.set_axis_off()
    ax.set_title(title, fontsize=11)


def main():
    parts = cad.build()
    refs = chk.ref_solids()
    everything = list(parts.items()) + list(refs.items())
    cover_names = {k for k in parts if k.startswith(("cover_", "keycap_", "hinge_cover"))} | \
                  {k for k in refs if k.startswith(("cover.", "PCB_cover"))}
    front_names = {k for k in parts if k.startswith(("main_front", "dpad", "a_button", "pill_", "menu_button",
                                                     "dome_", "light_", "red_dots", "green_window"))}
    views = [
        ("Open (cover swung out on the hinge)", everything, 24, -35),
        ("Cover hidden: 2.4\" screen and front", [(k, s) for k, s in everything if k not in cover_names], 18, -28),
        ("Front shell hidden: display, mainboard, AA holder",
         [(k, s) for k, s in everything if k not in cover_names and k not in front_names], 22, -30),
    ]
    fig = plt.figure(figsize=(24, 9.5), dpi=120)
    for i, (title, items, el, az) in enumerate(views):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        draw(ax, items, el, az, title)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.92, wspace=0)
    fig.suptitle("Pokedex assembly (rev C.4, HS24CG003-ARX 2.4\" display)", fontsize=15)
    out = HERE.parent / "renders"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "assembly.png", bbox_inches="tight", facecolor="white")
    print(out / "assembly.png")


if __name__ == "__main__":
    main()
