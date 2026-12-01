"""D2 review renders: top and bottom views of a routed board from the exact geometry imported into
EasyEDA (pads from pcb_export_pads.js, tracks/vias from routing/<board>_routes.json).
Writes hardware/renders/<board>_top.png and <board>_bottom.png.  Usage: python tools/render_board.py mainboard cover
"""
import json
import math
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mp  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import layout  # noqa: E402

MIL = 0.0254


def render(board):
    pads = json.loads((ROOT / "routing" / f"{board}_pads.json").read_text())
    routes = json.loads((ROOT / "routing" / f"{board}_routes.json").read_text())
    outline = layout.MAIN_OUTLINE if board == "mainboard" else layout.COVER_OUTLINE
    holes = layout.MAIN_HOLES if board == "mainboard" else layout.COVER_HOLES
    for side, L, col in (("top", 0, "#c83737"), ("bottom", 1, "#3770c8")):
        fig, ax = plt.subplots(figsize=(9, 9.6), dpi=130)
        ax.set_facecolor("#0d3b1e")
        ax.add_patch(mp.Polygon(outline, closed=True, fc="#1d6b37", ec="#e8e8a0", lw=1.2, alpha=0.9))   # GND pour
        for x, y, d, _ in holes:
            ax.add_patch(mp.Circle((x, y), d / 2, fc="black", ec="#e8e8a0"))
        for t in routes["tracks"]:
            if t["layer"] != L:
                continue
            xs, ys = zip(*t["pts"])
            ax.plot(xs, ys, color=col, lw=t["w"] * 3.2, solid_capstyle="round", zorder=3)
        for v in routes["vias"]:
            ax.add_patch(mp.Circle((v["x"], v["y"]), 0.3, fc="#d0d0d0", ec="k", lw=0.3, zorder=5))
        for p in pads["pads"]:
            on = p["layer"] == 12 or (p["layer"] == 1 and L == 0) or (p["layer"] == 2 and L == 1)
            if not on:
                continue
            x, y = p["x"] * MIL, p["y"] * MIL
            if p["shape"] == "POLYGON":
                nums = [v for v in p["w"] if not isinstance(v, str)]
                pts = [(nums[k] * MIL, nums[k + 1] * MIL) for k in range(0, len(nums), 2)]
                ax.add_patch(mp.Polygon(pts, closed=True, fc="#d4af37", zorder=4))
                continue
            w, h = p["w"] * MIL, (p.get("h") or p["w"]) * MIL
            r = mp.Rectangle((x - w / 2, y - h / 2), w, h, fc="#d4af37", zorder=4)
            r.set_transform(matplotlib.transforms.Affine2D().rotate_deg_around(x, y, p["rot"]) + ax.transData)
            ax.add_patch(r)
            if p["hole"]:
                ax.add_patch(mp.Circle((x, y), 0.4, fc="black", zorder=6))
        if L == 0:
            for c in pads["comps"]:
                b = c["bbox"]
                cx, cy = (b["minX"] + b["maxX"]) / 2 * MIL, (b["minY"] + b["maxY"]) / 2 * MIL
                ax.text(cx, cy, c["ref"], color="white", fontsize=5, ha="center", va="center", zorder=7)
        ax.set_aspect("equal")
        xs, ys = zip(*outline)
        ax.set_xlim(min(xs) - 2, max(xs) + 2)
        ax.set_ylim(min(ys) - 2, max(ys) + 2)
        if L == 1:
            ax.invert_xaxis()   # bottom view, as seen from the back
        n = sum(1 for t in routes["tracks"] if t["layer"] == L)
        ax.set_title(f"{board} — {side} copper ({n} tracks, {len(routes['vias'])} vias) — mm, "
                     f"{'viewed from the back' if L else 'component side'}", fontsize=9)
        out = ROOT / "renders" / f"{board}_{side}.png"
        fig.savefig(out, bbox_inches="tight")
        plt.close(fig)
        print(out)


if __name__ == "__main__":
    for b in sys.argv[1:] or ["mainboard", "cover"]:
        render(b)
