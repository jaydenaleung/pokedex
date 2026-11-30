"""Small 2-layer grid maze router (A* on a 0.05 mm grid) for the Pokédex boards.

Why: EasyEDA Pro's built-in autorouter needs JLC's cloud/local router service, which is not
available in this half-offline install. This router reads the exact pad geometry exported
from EasyEDA (eda_scripts/pcb_export_pads.js), routes every net with clearance checked by a
Euclidean distance transform, and writes tracks + vias for eda_scripts/pcb_import_routes.js.
EasyEDA's DRC is the final authority.

Rules (mm): clearance 0.16 routed (JLC min 0.152) + 0.036 rasterisation margin,
edge keep-out 0.35, via 0.6/0.3, track 0.25 (0.4 on wide nets that touch no fine-pitch pad).
"""
import heapq
import json
import math
import pathlib
import sys
import time

import numpy as np
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import layout  # noqa: E402

G = 0.05                 # grid pitch, mm
CLR = 0.16 + 0.035       # clearance vs rasterised copper (copper is rasterised +G/2 so error <= G/sqrt2)
PADR = G / 2             # rasterisation dilation
EDGE = 0.35              # copper to board edge
VIA_D, VIA_H = 0.6, 0.3
MIL = 0.0254
W_DEFAULT = 0.25
W_WIDE = 0.4
WIDE_NETS = {"VBAT_RAW", "VBUS", "SPK_A", "SPK_B"}
VIA_COST = 300
ORTH, DIAG = 10, 14


class Board:
    def __init__(self, name):
        self.name = name
        d = json.loads((ROOT / "routing" / f"{name}_pads.json").read_text())
        self.pads = d["pads"]
        self.comps = {c["ref"]: c for c in d["comps"]}
        outline = layout.MAIN_OUTLINE if name == "mainboard" else layout.COVER_OUTLINE
        holes = layout.MAIN_HOLES if name == "mainboard" else layout.COVER_HOLES
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        self.x0, self.y0 = min(xs) - 2, min(ys) - 2
        self.W = int((max(xs) - self.x0 + 2) / G) + 1
        self.H = int((max(ys) - self.y0 + 2) / G) + 1
        jj, ii = np.meshgrid(np.arange(self.W), np.arange(self.H))
        self.X = self.x0 + jj * G
        self.Y = self.y0 + ii * G
        nets = sorted({p["net"] for p in self.pads if p["net"]})
        self.nets = nets
        self.nid = {n: k for k, n in enumerate(nets)}
        # owner: -1 empty, -2 keep-out, >=0 net id ; one per layer (0 top, 1 bottom)
        self.own = np.full((2, self.H, self.W), -1, np.int32)
        inside = self.poly_mask(outline)
        out = ~inside
        out = ndimage.binary_dilation(out, iterations=int(round((EDGE - CLR) / G)) + 1)
        self.own[:, out] = -2
        for x, y, dia, _ in holes:
            m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= (dia / 2 + 0.1) ** 2
            self.own[:, m] = -2
        self.pad_cells = []        # per pad: (layers, mask indices)
        self.padmap = np.full((2, self.H, self.W), -1, np.int32)
        for k, p in enumerate(self.pads):
            m = self.pad_mask(p)
            layers = [0] if p["layer"] == 1 else [1] if p["layer"] == 2 else [0, 1]
            idx = np.nonzero(m)
            self.pad_cells.append((layers, idx))
            for L in ((0, 1) if p["hole"] else layers):
                self.padmap[L][idx] = k
            if not p["net"]:
                for L in layers:
                    self.own[L][idx] = -2
                continue
            for L in layers:
                self.own[L][idx] = self.nid[p["net"]]
            if p["hole"]:   # plated hole: copper on both layers
                for L in (0, 1):
                    self.own[L][idx] = self.nid[p["net"]]
        self.keepouts()
        # no vias inside or touching SMD pads (solder wicking)
        smd = np.zeros((self.H, self.W), bool)
        for p, (lay, idx) in zip(self.pads, self.pad_cells):
            if not p["hole"]:
                smd[idx] = True
        self.no_via = ndimage.binary_dilation(smd, iterations=int(math.ceil((VIA_D / 2 + 0.1) / G)))
        self.tracks, self.vias = [], []

    # ---------- geometry helpers
    def poly_mask(self, pts):
        x, y = self.X, self.Y
        inside = np.zeros(x.shape, bool)
        n = len(pts)
        for k in range(n):
            x1, y1 = pts[k]
            x2, y2 = pts[(k + 1) % n]
            cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1)
            inside ^= cond
        return inside

    def pad_mask(self, p):
        cx, cy = p["x"] * MIL, p["y"] * MIL
        if p["shape"] == "POLYGON":
            src = p["w"]
            nums = [v for v in src if not isinstance(v, str)]
            pts = [(nums[k] * MIL, nums[k + 1] * MIL) for k in range(0, len(nums), 2)]
            return ndimage.binary_dilation(self.poly_mask(pts))
        w, h = p["w"] * MIL + 2 * PADR, (p.get("h") or p["w"]) * MIL + 2 * PADR
        th = math.radians(p["rot"])
        dx, dy = self.X - cx, self.Y - cy
        lx = dx * math.cos(th) + dy * math.sin(th)
        ly = -dx * math.sin(th) + dy * math.cos(th)
        if p["shape"] == "ELLIPSE":
            return (lx / (w / 2)) ** 2 + (ly / (h / 2)) ** 2 <= 1
        if p["shape"] == "OVAL":
            r = min(w, h) / 2
            if w >= h:
                ex = np.clip(np.abs(lx) - (w / 2 - r), 0, None)
                return ex ** 2 + ly ** 2 <= r ** 2
            ey = np.clip(np.abs(ly) - (h / 2 - r), 0, None)
            return lx ** 2 + ey ** 2 <= r ** 2
        return (np.abs(lx) <= w / 2) & (np.abs(ly) <= h / 2)

    def keepouts(self):
        if self.name != "mainboard" or "U1" not in self.comps:
            return
        # ESP32 module: no top copper under the body (except its pads); no copper under the antenna
        x, y = layout.MAIN["U1"][:2]
        body = (np.abs(self.X - x) <= 9.1) & (self.Y >= y - 9.3) & (self.Y <= y + 16.6)
        top_free = body & (self.own[0] == -1)
        self.own[0][top_free] = -2
        ant = (np.abs(self.X - x) <= 9.1) & (self.Y >= y + 9.4) & (self.Y <= y + 16.6)
        for L in (0, 1):
            self.own[L][ant & (self.own[L] == -1)] = -2

    def ij(self, x, y):
        return int(round((y - self.y0) / G)), int(round((x - self.x0) / G))

    def xy(self, i, j):
        return self.x0 + j * G, self.y0 + i * G

    # ---------- legality for one net inside a window
    def legal(self, n, w, win):
        i0, i1, j0, j1 = win
        pad = int(math.ceil((w / 2 + CLR) / G)) + 2
        a0, a1 = max(0, i0 - pad), min(self.H, i1 + pad)
        b0, b1 = max(0, j0 - pad), min(self.W, j1 + pad)
        res = []
        for L in (0, 1):
            o = self.own[L, a0:a1, b0:b1]
            other = (o != -1) & (o != n)
            dist = ndimage.distance_transform_edt(~other) * G
            ok = dist >= (w / 2 + CLR)
            res.append(ok[i0 - a0:i1 - a0, j0 - b0:j1 - b0])
        lg = np.stack(res)
        # via legality: both layers clear for a via pad
        vres = []
        for L in (0, 1):
            o = self.own[L, a0:a1, b0:b1]
            other = (o != -1) & (o != n)
            dist = ndimage.distance_transform_edt(~other) * G
            vres.append((dist >= VIA_D / 2 + CLR)[i0 - a0:i1 - a0, j0 - b0:j1 - b0])
        vlg = vres[0] & vres[1] & ~self.no_via[i0:i1, j0:j1]
        return lg, vlg

    # ---------- A*
    def astar(self, n, w, src, tgt, win):
        """src/tgt: lists of (L, i, j). Returns list of (L, i, j) or None."""
        i0, i1, j0, j1 = win
        lg, vlg = self.legal(n, w, win)
        Hh, Ww = i1 - i0, j1 - j0
        tset = np.zeros((2, Hh, Ww), bool)
        for L, i, j in tgt:
            if i0 <= i < i1 and j0 <= j < j1:
                tset[L, i - i0, j - j0] = True
        tset &= lg
        if not tset.any():
            return None
        ti, tj = np.nonzero(tset.any(0))
        tb = (ti.min(), ti.max(), tj.min(), tj.max())

        def h(i, j):
            di = 0 if tb[0] <= i <= tb[1] else min(abs(i - tb[0]), abs(i - tb[1]))
            dj = 0 if tb[2] <= j <= tb[3] else min(abs(j - tb[2]), abs(j - tb[3]))
            return ORTH * max(di, dj) + (DIAG - ORTH) * min(di, dj)

        gsc = np.full((2, Hh, Ww), np.iinfo(np.int32).max, np.int32)
        par = np.full((2, Hh, Ww), -1, np.int64)
        openq = []
        for L, i, j in src:
            ii, jj = i - i0, j - j0
            if 0 <= ii < Hh and 0 <= jj < Ww and lg[L, ii, jj]:
                gsc[L, ii, jj] = 0
                heapq.heappush(openq, (h(ii, jj), 0, L, ii, jj))
        moves = [(0, 1, ORTH), (0, -1, ORTH), (1, 0, ORTH), (-1, 0, ORTH),
                 (1, 1, DIAG), (1, -1, DIAG), (-1, 1, DIAG), (-1, -1, DIAG)]
        size = Hh * Ww
        expanded = 0
        while openq:
            f, g, L, i, j = heapq.heappop(openq)
            if g > gsc[L, i, j]:
                continue
            expanded += 1
            if tset[L, i, j]:
                path = []
                k = L * size + i * Ww + j
                while k >= 0:
                    LL, rem = divmod(k, size)
                    ii, jj = divmod(rem, Ww)
                    path.append((LL, ii + i0, jj + j0))
                    k = par[LL, ii, jj]
                return path[::-1]
            if expanded > 3_000_000:
                return None
            for di, dj, c in moves:
                ni, nj = i + di, j + dj
                if not (0 <= ni < Hh and 0 <= nj < Ww) or not lg[L, ni, nj]:
                    continue
                if di and dj and not (lg[L, i + di, j] and lg[L, i, j + dj]):
                    continue
                pref = (L == 0 and di != 0 and dj == 0) or (L == 1 and dj != 0 and di == 0)
                ng = g + c + (3 if pref else 0)
                if ng < gsc[L, ni, nj]:
                    gsc[L, ni, nj] = ng
                    par[L, ni, nj] = L * size + i * Ww + j
                    heapq.heappush(openq, (ng + h(ni, nj), ng, L, ni, nj))
            if vlg[i, j]:
                nL = 1 - L
                ng = g + VIA_COST
                if lg[nL, i, j] and ng < gsc[nL, i, j]:
                    gsc[nL, i, j] = ng
                    par[nL, i, j] = L * size + i * Ww + j
                    heapq.heappush(openq, (ng + h(i, j), ng, nL, i, j))
        return None

    # ---------- path post-processing
    def simplify(self, n, w, path, win):
        lg, _ = self.legal(n, w, win)
        i0, _, j0, _ = win

        def clear(a, b):
            L, ia, ja = a
            _, ib, jb = b
            steps = max(abs(ib - ia), abs(jb - ja)) * 2 + 1
            for t in np.linspace(0, 1, steps):
                ii = int(round(ia + (ib - ia) * t)) - i0
                jj = int(round(ja + (jb - ja) * t)) - j0
                if not lg[L, ii, jj]:
                    return False
            return True

        segs, vias = [], []
        run = [path[0]]
        for p in path[1:]:
            if p[0] != run[-1][0]:
                segs.append(run)
                vias.append(p)
                run = [p]
            else:
                run.append(p)
        segs.append(run)
        out = []
        for run in segs:
            pts = [run[0]]
            k = 0
            while k < len(run) - 1:
                m = len(run) - 1
                while m > k + 1 and not clear(run[k], run[m]):
                    m = max(k + 1, (k + m) // 2) if m - k > 64 else m - 1
                pts.append(run[m])
                k = m
            out.append(pts)
        return out, vias

    def paint_segment(self, n, L, a, b, w):
        (xa, ya), (xb, yb) = a, b
        r = w / 2
        i_lo, j_lo = self.ij(min(xa, xb) - r - G, min(ya, yb) - r - G)
        i_hi, j_hi = self.ij(max(xa, xb) + r + G, max(ya, yb) + r + G)
        i_lo, j_lo = max(0, i_lo), max(0, j_lo)
        X = self.X[i_lo:i_hi + 1, j_lo:j_hi + 1]
        Y = self.Y[i_lo:i_hi + 1, j_lo:j_hi + 1]
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy or 1e-12
        t = np.clip(((X - xa) * dx + (Y - ya) * dy) / L2, 0, 1)
        d2 = (X - xa - t * dx) ** 2 + (Y - ya - t * dy) ** 2
        sub = self.own[L, i_lo:i_hi + 1, j_lo:j_hi + 1]
        rr = (r + PADR) ** 2
        sub[(d2 <= rr) & (sub == -1)] = n
        return (i_lo, i_hi, j_lo, j_hi, d2 <= rr)

    # ---------- net routing
    def route_net(self, net, log):
        n = self.nid[net]
        w = W_WIDE if net in WIDE_NETS else W_DEFAULT
        pads = [k for k, p in enumerate(self.pads) if p["net"] == net]
        if len(pads) < 2:
            return True
        tree = np.zeros((2, self.H, self.W), bool)
        done = {pads[0]}
        for L in self.pad_cells[pads[0]][0]:
            tree[L][self.pad_cells[pads[0]][1]] = True
        if self.pads[pads[0]]["hole"]:
            tree[:, self.pad_cells[pads[0]][1][0], self.pad_cells[pads[0]][1][1]] = True
        ok = True
        while len(done) < len(pads):
            # nearest unconnected pad to the tree (by pad centre)
            tc = [(self.pads[k]["x"] * MIL, self.pads[k]["y"] * MIL) for k in done]
            best = min((k for k in pads if k not in done),
                       key=lambda k: min(math.hypot(self.pads[k]["x"] * MIL - x, self.pads[k]["y"] * MIL - y) for x, y in tc))
            layers, idx = self.pad_cells[best]
            if self.pads[best]["hole"]:
                layers = [0, 1]
            src = [(L, i, j) for L in layers for i, j in zip(*idx)]
            ti, tj = np.nonzero(tree.any(0))
            si, sj = idx
            margin = int(6 / G)
            for attempt in range(2):
                win = (max(0, min(si.min(), ti.min()) - margin), min(self.H, max(si.max(), ti.max()) + margin + 1),
                       max(0, min(sj.min(), tj.min()) - margin), min(self.W, max(sj.max(), tj.max()) + margin + 1))
                if attempt:
                    win = (0, self.H, 0, self.W)
                i0, i1, j0, j1 = win
                tL, tI, tJ = np.nonzero(tree[:, i0:i1, j0:j1])
                tgt = list(zip(tL, tI + i0, tJ + j0))
                path = self.astar(n, w, src, tgt, win)
                if path:
                    break
            if not path:
                log.append(f"FAIL {net}: pad {self.pads[best]['ref']}.{self.pads[best]['pin']}")
                ok = False
                done.add(best)
                continue
            runs, vias = self.simplify(n, w, path, win)
            pruns = [(run[0][0], [self.xy(i, j) for _, i, j in run]) for run in runs]
            # exact anchors: EasyEDA only connects coincident endpoints (pad/via centre, track centre-line)
            sc = (self.pads[best]["x"] * MIL, self.pads[best]["y"] * MIL)
            if pruns[0][1][0] != sc:
                pruns[0][1].insert(0, sc)
            Le, pe = pruns[-1]
            _, ie, je = path[-1]
            anc = self.anchor(net, Le, ie, je, w)
            if anc and anc != pe[-1]:
                pe.append(anc)
            lgm, _ = self.legal(n, w, win)
            pruns = [(L, self.merge_small_angles(pts, lgm, win, L)) for L, pts in pruns]
            runs = [[(L,) + self.ij(x, y) for x, y in pts] for L, pts in pruns]
            for (L, pts) in pruns:
                for a, b in zip(pts, pts[1:]):
                    i_lo, i_hi, j_lo, j_hi, m = self.paint_segment(n, L, a, b, w)
                    tree[L, i_lo:i_hi + 1, j_lo:j_hi + 1] |= m
                if len(pts) > 1:
                    self.tracks.append({"net": net, "layer": int(L), "w": w, "pts": [[float(x), float(y)] for x, y in pts]})
                else:  # single-point run (pad reached directly): still mark it connected
                    i, j = self.ij(*pts[0])
                    tree[L, i, j] = True
            for L, i, j in vias:
                x, y = self.xy(i, j)
                self.vias.append({"net": net, "x": round(float(x), 3), "y": round(float(y), 3)})
                m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= (VIA_D / 2) ** 2
                for LL in (0, 1):
                    self.own[LL][m & (self.own[LL] == -1)] = n
                    tree[LL][m] = True
            # the source pad is now part of the connected tree
            for L in layers:
                tree[L][idx] = True
            done.add(best)
        return ok

    def anchor(self, net, L, i, j, w):
        """Exact connection point for a path that ended on own-net copper at cell (L, i, j)."""
        x, y = self.xy(i, j)
        for v in self.vias:
            if v["net"] == net and math.hypot(v["x"] - x, v["y"] - y) <= VIA_D / 2 + G:
                return (v["x"], v["y"])
        k = self.padmap[L, i, j]
        if k >= 0 and self.pads[k]["net"] == net:
            return (self.pads[k]["x"] * MIL, self.pads[k]["y"] * MIL)
        best, bd, bw = None, 1e9, 0
        for t in self.tracks:
            if t["net"] != net or t["layer"] != L:
                continue
            for (xa, ya), (xb, yb) in zip(t["pts"], t["pts"][1:]):
                dx, dy = xb - xa, yb - ya
                L2 = dx * dx + dy * dy or 1e-12
                tt = min(1, max(0, ((x - xa) * dx + (y - ya) * dy) / L2))
                fx, fy = xa + tt * dx, ya + tt * dy
                d = math.hypot(fx - x, fy - y)
                if d < bd:
                    bd, best, bw = d, (fx, fy), t["w"]
        if best and bd <= bw / 2 + w / 2 + G:
            return best
        return None

    def merge_small_angles(self, pts, lg, win, L, max_deg=3.0):
        """EasyEDA merges nearly collinear consecutive segments; do it ourselves when it stays legal."""
        i0, _, j0, _ = win

        def clear(L_unused, a, b):
            n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / (G / 2)) + 2
            for t in np.linspace(0, 1, n):
                ii, jj = self.ij(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                ii -= i0
                jj -= j0
                if not (0 <= ii < lg.shape[1] and 0 <= jj < lg.shape[2]):
                    return False
                if not lg[L, ii, jj]:
                    return False
            return True

        out = list(pts)
        changed = True
        while changed and len(out) > 2:
            changed = False
            for k in range(1, len(out) - 1):
                a, b, c = out[k - 1], out[k], out[k + 1]
                a1 = math.atan2(b[1] - a[1], b[0] - a[0])
                a2 = math.atan2(c[1] - b[1], c[0] - b[0])
                d = abs((a2 - a1 + math.pi) % (2 * math.pi) - math.pi)
                if math.degrees(d) < max_deg and clear(None, a, c):
                    del out[k]
                    changed = True
                    break
        return out

    def snapshot(self):
        return self.own.copy(), list(self.tracks), list(self.vias)

    def restore(self, s):
        self.own, self.tracks, self.vias = s[0].copy(), list(s[1]), list(s[2])


def net_order(b):
    span = {}
    for net in b.nets:
        ps = [p for p in b.pads if p["net"] == net]
        xs = [p["x"] for p in ps]
        ys = [p["y"] for p in ps]
        span[net] = (max(xs) - min(xs)) + (max(ys) - min(ys))
    first = [n for n in ("USB_DP", "USB_DN", "SW_BUCK", "FB_BUCK") if n in span]
    rest = sorted((n for n in b.nets if n not in first and n != "GND"), key=lambda n: span[n])
    return first + rest + (["GND"] if "GND" in span else [])


def run(name, order=None, tries=4):
    base = Board(name)
    clean = base.snapshot()
    order = order or net_order(base)
    best = None
    for t in range(tries):
        base.restore(clean)
        log, failed = [], []
        t0 = time.time()
        for net in order:
            if not base.route_net(net, log):
                failed.append(net)
        print(f"[{name}] try {t}: {len(failed)} failed nets {failed} in {time.time() - t0:.0f}s", flush=True)
        if best is None or len(failed) < len(best[1]):
            best = (base.snapshot(), failed, log)
        if not failed:
            break
        order = failed + [n for n in order if n not in failed]
    base.restore(best[0])
    out = {"board": name, "tracks": base.tracks, "vias": base.vias, "failed": best[1], "log": best[2],
           "rules": {"grid": G, "clearance": 0.16, "via": [VIA_D, VIA_H]}}
    (ROOT / "routing" / f"{name}_routes.json").write_text(json.dumps(out, indent=0))
    plot(base, name)
    return out


def plot(b, name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 10.6), dpi=110)
    img = np.zeros((b.H, b.W, 3))
    img[(b.own[0] == -2)] = (0.25, 0.25, 0.25)
    pad_any = np.zeros((b.H, b.W), bool)
    for lay, idx in b.pad_cells:
        pad_any[idx] = True
    img[pad_any] = (0.9, 0.8, 0.2)
    ax.imshow(img, origin="lower", extent=(b.x0, b.x0 + b.W * G, b.y0, b.y0 + b.H * G))
    for t in b.tracks:
        xs, ys = zip(*t["pts"])
        ax.plot(xs, ys, color=("#e33" if t["layer"] == 0 else "#39f"), lw=t["w"] * 3, alpha=0.85)
    for v in b.vias:
        ax.plot(v["x"], v["y"], "o", ms=3, mfc="w", mec="k", mew=0.5)
    ax.set_title(f"{name}: red = top, blue = bottom")
    fig.savefig(ROOT / "renders" / f"{name}_routing_preview.png", bbox_inches="tight")


if __name__ == "__main__":
    for nm in sys.argv[1:] or ["cover", "mainboard"]:
        r = run(nm)
        print(nm, "tracks", len(r["tracks"]), "vias", len(r["vias"]), "failed", r["failed"])
