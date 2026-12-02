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
import os
import math
import pathlib
import sys
import time

import numpy as np
from scipy import ndimage
import ctypes

_DLL = ctypes.CDLL(str(pathlib.Path(__file__).with_name("astar.dll")))
_ASTAR = _DLL.astar2
_ASTAR.restype = ctypes.c_int
_ASTAR.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import layout  # noqa: E402

G = 0.05                 # grid pitch, mm
CLR = 0.165 + 0.035      # clearance vs rasterised copper (rasterised +G/2; diagonal steps add <= G/sqrt2/2)
PADR = G / 2             # rasterisation dilation
EDGE = 0.35              # copper to board edge
VIA_D, VIA_H = 0.6, 0.3
MIL = 0.0254
W_DEFAULT = 0.25
W_WIDE = 0.4
WIDE_NETS = {"VBAT_RAW", "SPK_A", "SPK_B"}   # VBUS stays 0.25 (< 0.5 A): it must fan out of the 0.5 mm USB-C row   # (SW_BUCK stays 0.25: the buck is 0.5 mm pitch)
W_FINE = 0.15             # signal nets on the 0.5 mm-pitch ZIFs (JLC min 0.127): 0.25 mm tracks cannot fan into them side by side
FINE_REFS = ("J1", "J2", "J3", "J4")   # 0.5 mm-pitch rows: USB-C, display ZIF, hinge ZIFs
POWER_NETS = {"GND", "VIN_SYS", "3V3", "VBUS", "3V3_SW", "BL_K", "BL_A", "VBAT_RAW", "SPK_A", "SPK_B", "SW_BUCK"}
VIA_COST = 300
PREF_PENALTY = 10        # top layer runs horizontal, bottom vertical (classic 2-layer discipline)
ORTH, DIAG = 10, 14
MCP_OFFSETS = [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (0, 1, 1), (0, 1, -1), (0, -1, 1), (0, -1, -1),
               (1, 0, 0), (-1, 0, 0)]


class Board:
    def __init__(self, name):
        self.name = name
        d = json.loads((ROOT / "routing" / f"{name}_pads.json").read_text())
        self.pads = d["pads"]
        for p in self.pads:          # only multi-layer (12) pads are through-hole; SMD pads may carry a hole
            if p["layer"] != 12:     # attribute (USB-C power pads) but have copper on one layer only
                p["hole"] = None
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
        self.slot_ring, self.slot_net = np.zeros((self.H, self.W), bool), None
        # slotted plated holes (USB-C shell): EasyEDA wants 0.3 mm slot-to-track, the grid clearance gives 0.2
        for k, p in enumerate(self.pads):
            if p["hole"] and isinstance(p["hole"], list) and p["hole"][0] == "SLOT":
                lay, idx = self.pad_cells[k]
                m = np.zeros((self.H, self.W), bool)
                m[idx] = True
                ring = ndimage.binary_dilation(m, iterations=3) & ~m
                self.slot_ring |= ring & (self.own[0] == -1)
                self.slot_net = p["net"]
        self.keepouts()
        if self.name == "mainboard" and "J1" in layout.MAIN:
            # USB-C (TYPE-C-31-M-12) footprint "Slot Regions": not exported with the pads; located from the
            # EasyEDA DRC distances (mirror pair about the connector centre). 0.3 mm slot-to-copper margin included.
            jx, jy = layout.MAIN["J1"][:2]
            # no top-layer copper under the receptacle body (metal shell) between the board edge and the pad row
            body = (self.X <= jx + 1.7) & (self.Y >= jy - 5.0) & (self.Y <= jy + 5.0)
            self.own[0][body & (self.own[0] == -1)] = -2
            for y0, y1 in ((jy - 3.55, jy - 2.4), (jy + 2.4, jy + 3.55)):
                m = (self.X >= jx - 1.6) & (self.X <= jx + 1.65) & (self.Y >= y0) & (self.Y <= y1)
                for L in (0, 1):
                    self.own[L][m & (self.own[L] == -1)] = -2
        self.clean_own = self.own.copy()
        # no vias inside or touching SMD pads (solder wicking)
        smd = np.zeros((self.H, self.W), bool)
        for p, (lay, idx) in zip(self.pads, self.pad_cells):
            if not p["hole"] and not (p["ref"] == "U1" and p["pin"] == "41"):   # thermal pad: vias wanted
                smd[idx] = True
        self.no_via = ndimage.binary_dilation(smd, iterations=int(math.ceil((VIA_D / 2 + 0.1) / G)))
        tht = np.zeros((self.H, self.W), bool)   # hole-to-hole 0.3 mm: no via within 0.5 mm of a plated hole pad
        for p, (lay, idx) in zip(self.pads, self.pad_cells):
            if p["hole"]:
                tht[idx] = True
        self.no_via |= ndimage.binary_dilation(tht, iterations=int(math.ceil(0.5 / G)))
        self.tracks, self.vias = [], []
        self.fan = {}
        self.fine = {p["net"] for p in self.pads if p["ref"] in FINE_REFS and p["net"]} - POWER_NETS
        self.fanin_zones()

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
        self.own[0][top_free] = -3          # -3: no top tracks under the module, but vias are fine (EP thermal vias)
        ant = (np.abs(self.X - x) <= 9.1) & (self.Y >= y + 9.4) & (self.Y <= y + 16.6)
        for L in (0, 1):
            self.own[L][ant & (self.own[L] == -1)] = -2

    def fanin_zones(self):
        """In front of each 0.5 mm-pitch ZIF pad row, a net may use top-layer copper only in its own pad
        lanes, so nothing runs along the row and seals the other pins in."""
        self.zone = np.zeros((self.H, self.W), bool)
        self.lane = {}            # net -> mask of its lanes
        place = layout.MAIN if self.name == "mainboard" else layout.COVER
        for ref in FINE_REFS:
            if ref not in self.comps or ref not in place or ref == "J1":
                continue
            if ref == "J1":   # USB-C: the SMD signal row (the shell pins are through-hole)
                ps = [p for p in self.pads if p["ref"] == ref and p["layer"] == 1]
            else:
                ps = [p for p in self.pads if p["ref"] == ref and p["pin"].isdigit() and int(p["pin"]) <= 16]
            if not ps:
                continue
            xs = [p["x"] * MIL for p in ps]
            ys = [p["y"] * MIL for p in ps]
            ox, oy = place[ref][:2]
            along_y = (max(ys) - min(ys)) > (max(xs) - min(xs))
            depth, half = {"J2": 1.0, "J1": 1.2}.get(ref, 0.5), (0.4 if ref == "J2" else 0.22)   # J3 faces the board edge: short zone
            # nets that get a lane: multi-pad signal nets (power/GND leave on the body side, NC stubs need none)
            npads = {}
            for q in self.pads:
                if q["net"]:
                    npads[q["net"]] = npads.get(q["net"], 0) + 1
            laned = [p for p in ps if p["net"] and (p["net"] != "GND" or ref == "J1") and npads.get(p["net"], 0) > 1]
            if along_y:
                px = sum(xs) / len(xs)
                sgn = -1 if ox > px else 1
                ins = [k for k, p in enumerate(self.pads) if p in ps]
                edge = max((self.X[self.pad_cells[k][1]] * sgn).max() for k in ins) * sgn
                lo, hi = sorted((edge, edge + sgn * depth))
                z = (self.X >= lo) & (self.X <= hi) & (self.Y >= min(ys) - half) & (self.Y <= max(ys) + half)
                # J2: the display bus climbs from below-left, so lanes are staggered (top pin longest) and each
                # track levels off before the next one below it finishes climbing (no parallel 45 deg pairs at 0.5 mm)
                stag = []   # (staggered lanes were for the 0.5 mm display ZIF)
                if ref == "J3":
                    # J3 is fed from its body side too: every pin (GND included) gets a 1 mm lane there, so no
                    # track (e.g. the GND tree) runs along the pad ends and walls the signal pins off
                    edge2 = max((self.X[self.pad_cells[k][1]] * -sgn).max() for k in ins) * -sgn
                    l3, h3 = sorted((edge2, edge2 - sgn * 1.0))
                    z2 = (self.X >= l3) & (self.X <= h3) & (self.Y >= min(ys) - 0.25) & (self.Y <= max(ys) + 0.25)
                    z |= z2
                    for p in ps:
                        if p["net"] and npads.get(p["net"], 0) > 1:
                            m2 = z2 & (np.abs(self.Y - p["y"] * MIL) <= 0.25)
                            self.lane[p["net"]] = self.lane.get(p["net"], np.zeros_like(z)) | m2
                for p in laned:
                    d = depth + 0.6 * stag.index(p) if p in stag else depth
                    l2, h2 = sorted((edge, edge + sgn * d))
                    strip = (self.X >= l2) & (self.X <= h2) & (np.abs(self.Y - p["y"] * MIL) <= 0.25)
                    z |= strip
                    m = (self.X >= l2) & (self.X <= h2) & (np.abs(self.Y - p["y"] * MIL) <= half)
                    self.lane[p["net"]] = self.lane.get(p["net"], np.zeros_like(z)) | m
            else:
                py = sum(ys) / len(ys)
                sgn = -1 if oy > py else 1
                ins = [k for k, p in enumerate(self.pads) if p in ps]
                edge = max((self.Y[self.pad_cells[k][1]] * sgn).max() for k in ins) * sgn
                lo, hi = sorted((edge, edge + sgn * depth))
                z = (self.Y >= lo) & (self.Y <= hi) & (self.X >= min(xs) - half) & (self.X <= max(xs) + half)
                for p in laned:
                    if True:
                        m = z & (np.abs(self.X - p["x"] * MIL) <= half)
                        self.lane[p["net"]] = self.lane.get(p["net"], np.zeros_like(z)) | m
            self.zone |= z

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
        net = self.nets[n] if n >= 0 else None
        if net != self.slot_net:
            lg[:, self.slot_ring[i0:i1, j0:j1]] = False
        blk = self.zone[i0:i1, j0:j1]
        if net in self.lane:
            blk = blk & ~self.lane[net][i0:i1, j0:j1]
        lg[0] &= ~blk
        # via legality: both layers clear for a via pad
        vres = []
        for L in (0, 1):
            o = self.own[L, a0:a1, b0:b1]
            other = (o != -1) & (o != n) & (o != -3)
            dist = ndimage.distance_transform_edt(~other) * G
            vres.append((dist >= VIA_D / 2 + CLR)[i0 - a0:i1 - a0, j0 - b0:j1 - b0])
        vlg = vres[0] & vres[1] & ~self.no_via[i0:i1, j0:j1] & ~self.zone[i0:i1, j0:j1]   # no vias in ZIF fan-in zones
        # EasyEDA hole-to-hole 0.3 mm also applies within a net: keep same-net via centres >= 0.65 mm apart
        net = self.nets[n] if n >= 0 else None
        for v in self.vias:
            if v["net"] != net:
                continue
            vi, vj = self.ij(v["x"], v["y"])
            r = int(math.ceil(0.65 / G))
            if i0 - r <= vi < i1 + r and j0 - r <= vj < j1 + r:
                a0, a1, b0, b1 = max(i0, vi - r), min(i1, vi + r + 1), max(j0, vj - r), min(j1, vj + r + 1)
                sub = vlg[a0 - i0:a1 - i0, b0 - j0:b1 - j0]
                yy, xx = np.mgrid[a0:a1, b0:b1]
                sub &= ((yy - vi) ** 2 + (xx - vj) ** 2) * G * G >= 0.65 ** 2
        return lg, vlg

    # ---------- A*
    def astar(self, n, w, src, tgt, win):
        """src/tgt: lists of (L, i, j). Returns list of (L, i, j) or None."""
        i0, i1, j0, j1 = win
        i0_, i1_, j0_, j1_ = win
        lg = self._lg[:, i0_:i1_, j0_:j1_]
        vlg = self._vlg[i0_:i1_, j0_:j1_]
        Hh, Ww = i1 - i0, j1 - j0
        tset = np.zeros((2, Hh, Ww), bool)
        for L, i, j in tgt:
            if i0 <= i < i1 and j0 <= j < j1:
                tset[L, i - i0, j - j0] = True
        tset &= lg
        if not tset.any():
            return None
        # compiled A* (tools/astar.cpp -> astar.dll, built with `python -m ziglang c++ -O2 -shared`)
        lgc = np.ascontiguousarray(lg, dtype=np.uint8)
        vlc = np.ascontiguousarray(vlg & lg[0] & lg[1], dtype=np.uint8)
        tgc = np.ascontiguousarray(tset, dtype=np.uint8)
        srcs = [(L, i - i0, j - j0) for L, i, j in src if 0 <= i - i0 < Hh and 0 <= j - j0 < Ww]
        if not srcs:
            return None
        sarr = np.ascontiguousarray(np.array(srcs, dtype=np.int32).ravel())
        maxo = 4 * (Hh + Ww) * 8
        out = np.zeros(3 * maxo, dtype=np.int32)
        n_ = _ASTAR(lgc.ctypes.data, vlc.ctypes.data, tgc.ctypes.data, Hh, Ww, sarr.ctypes.data, len(srcs),
                    VIA_COST, PREF_PENALTY, out.ctypes.data, maxo)
        if n_ <= 0:
            return None
        o = out[:3 * n_].reshape(-1, 3)
        return [(int(L), int(i) + i0, int(j) + j0) for L, i, j in o]

    # ---------- path post-processing
    def simplify(self, n, w, path, win):
        lg = self._lg[:, win[0]:win[1], win[2]:win[3]]
        i0, _, j0, _ = win

        def clear(a, b):
            L, ia, ja = a
            _, ib, jb = b
            di, dj = ib - ia, jb - ja
            if di and dj and abs(di) != abs(dj):
                return False          # octilinear tracks only (0 / 45 / 90 deg) - keeps channels usable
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
        w = self.width(net)
        pads = [k for k, p in enumerate(self.pads) if p["net"] == net]
        if len(pads) < 2:
            return True
        self._lg, self._vlg = self.legal(n, w, (0, self.H, 0, self.W))
        tree = np.zeros((2, self.H, self.W), bool)
        done = {pads[0]}
        for L, i, j in self.pad_src(pads[0]):
            tree[L, i, j] = True
        ok = True
        while len(done) < len(pads):
            # nearest unconnected pad to the tree (by pad centre)
            tc = [(self.pads[k]["x"] * MIL, self.pads[k]["y"] * MIL) for k in done]
            best = min((k for k in pads if k not in done),
                       key=lambda k: min(math.hypot(self.pads[k]["x"] * MIL - x, self.pads[k]["y"] * MIL - y) for x, y in tc))
            layers, idx = self.pad_cells[best]
            if self.pads[best]["hole"]:
                layers = [0, 1]
            src = self.pad_src(best)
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
            if best in self.fan:
                fx, fy = self.fan[best]
                x0_, y0_ = self.xy(path[0][1], path[0][2])
                if math.hypot(x0_ - fx, y0_ - fy) <= VIA_D / 2 + G:
                    sc = (fx, fy)
            if pruns[0][1][0] != sc:
                pruns[0][1].insert(0, sc)
            Le, pe = pruns[-1]
            _, ie, je = path[-1]
            anc = self.anchor(net, Le, ie, je, w)
            if anc and anc != pe[-1]:
                pe.append(anc)
            lgm = self._lg[:, win[0]:win[1], win[2]:win[3]]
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
                r = int(math.ceil(0.65 / G))   # same-net via spacing for the rest of this net
                a0, a1, b0, b1 = max(0, i - r), min(self.H, i + r + 1), max(0, j - r), min(self.W, j + r + 1)
                yy, xx = np.mgrid[a0:a1, b0:b1]
                self._vlg[a0:a1, b0:b1] &= ((yy - i) ** 2 + (xx - j) ** 2) * G * G >= 0.65 ** 2
                m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= (VIA_D / 2 + PADR) ** 2   # same margin as other copper
                for LL in (0, 1):
                    self.own[LL][m & (self.own[LL] == -1)] = n
                    tree[LL][m] = True
            # the source pad (and its fan-out via) is now part of the connected tree
            for L, i, j in src:
                tree[L, i, j] = True
            done.add(best)
        return ok

    def width(self, net):
        return W_WIDE if net in WIDE_NETS else W_FINE if net in self.fine else W_DEFAULT

    def pad_src(self, k):
        layers, idx = self.pad_cells[k]
        if self.pads[k]["hole"]:
            layers = [0, 1]
        cells = [(L, i, j) for L in layers for i, j in zip(*idx)]
        if k in self.fan:
            (i0, i1, j0, j1), m = self.seg_mask(self.fan[k], self.fan[k], VIA_D / 2)
            ii, jj = np.nonzero(m)
            cells += [(L, i + i0, j + j0) for L in (0, 1) for i, j in zip(ii, jj)]
        return cells

    def fanout_u1(self, log):
        """Escape every ESP32 signal pin before anything else is routed: a short top-layer stub straight
        out from the module edge to a via (staggered 1.3 / 2.3 mm so the vias leave channels). The rest of
        the net then starts from that via, and the bottom layer under the module is free to use."""
        if "U1" not in self.comps:
            return
        ux, uy = layout.MAIN["U1"][:2]
        for k, p in enumerate(self.pads):
            if p["ref"] != "U1" or not p["net"] or p["net"] == "GND" or p["pin"] == "41":
                continue
            if sum(1 for q in self.pads if q["net"] == p["net"]) < 2:
                continue
            cx, cy = p["x"] * MIL, p["y"] * MIL
            d = (0.0, -1.0) if cy < uy - 8 else (-1.0, 0.0) if cx < ux else (1.0, 0.0)
            n = self.nid[p["net"]]
            ci, cj = self.ij(cx, cy)
            m = int(4.5 / G)
            win = (max(0, ci - m), min(self.H, ci + m + 1), max(0, cj - m), min(self.W, cj + m + 1))
            lg, vlg = self.legal(n, W_DEFAULT, win)
            first = 1.3 if int(p["pin"]) % 2 else 2.3
            placed = False
            for dist in (first, 2.3 if first == 1.3 else 1.3, 3.3, 1.8, 2.8):
                vx, vy = cx + d[0] * dist, cy + d[1] * dist
                vi, vj = self.ij(vx, vy)
                vi, vj = vi - win[0], vj - win[2]
                if not (vlg[vi, vj] and lg[0, vi, vj] and lg[1, vi, vj]):
                    continue
                okline = all(lg[0, self.ij(cx + d[0] * t, cy + d[1] * t)[0] - win[0],
                                self.ij(cx + d[0] * t, cy + d[1] * t)[1] - win[2]]
                             for t in np.arange(0.75, dist + 1e-9, G / 2))
                if not okline:
                    continue
                vx, vy = self.xy(*self.ij(vx, vy))
                self.paint_segment(n, 0, (cx, cy), (vx, vy), W_DEFAULT)
                self.tracks.append({"net": p["net"], "layer": 0, "w": W_DEFAULT, "fixed": True,
                                    "pts": [[cx, cy], [float(vx), float(vy)]]})
                self.vias.append({"net": p["net"], "x": round(float(vx), 3), "y": round(float(vy), 3), "fixed": True})
                self.paint_via(n, vx, vy)
                self.fan[k] = (round(float(vx), 3), round(float(vy), 3))
                placed = True
                break
            if not placed:
                log.append(f"fan-out failed: U1.{p['pin']} {p['net']}")

    # USB-C TYPE-C-31-M-12 escape (pads at x = J1 + 2.474 mm, 0.5 mm pitch, y relative to the J1 centre).
    # D- pair (B7/A7) joined on the bottom, D+ pair (A6/B6) on top beyond the D- vias, VBUS pads joined by a
    # bottom column; CC1/CC2/GND drop to vias. Minimum clearance 0.175 mm (EasyEDA rule 0.152).
    J1_ESCAPE = {   # pin: (net, layer-0 polyline as (dx, dy) from the pad centre's x and the J1 centre, via (dx, dy))
        "A1B12": ([(2.474, 3.2), (4.0, 3.2)], (4.0, 3.2)),
        "B1A12": ([(2.474, -3.2), (4.0, -3.2)], (4.0, -3.2)),
        "A4B9": ([(2.474, 2.4), (5.4, 2.4)], (5.4, 2.4)),
        "B4A9": ([(2.474, -2.4), (5.4, -2.4)], (5.4, -2.4)),
        "A5": ([(2.474, 1.25), (3.35, 1.25), (3.9, 1.8), (6.4, 1.8)], (6.4, 1.8)),
        "B5": ([(2.474, -1.75), (4.1, -1.75)], (4.1, -1.75)),
        "B7": ([(2.474, 0.75), (3.45, 0.75), (3.75, 1.05), (4.55, 1.05)], (4.55, 1.05)),
        "A7": ([(2.474, -0.25), (3.7, -0.25), (3.95, -0.5), (4.55, -0.5)], (4.55, -0.5)),
        "A6": ([(2.474, 0.25), (5.2, 0.25), (5.7, -0.25), (5.7, -0.7), (6.4, -0.7)], (6.4, -0.7)),
        "B6": ([(2.474, -0.75), (3.4, -0.75), (3.85, -1.2), (5.2, -1.2), (5.7, -0.7)], None),
    }
    J1_BOTTOM = [("USB_DN", [(4.55, 1.05), (4.55, -0.5)]), ("VBUS", [(5.4, 2.4), (5.4, -2.4)])]

    def fanout_j1(self):
        if "J1" not in self.comps or self.name != "mainboard":
            return
        jx, jy = layout.MAIN["J1"][:2]
        pads = {p["pin"]: (k, p) for k, p in enumerate(self.pads) if p["ref"] == "J1" and p["layer"] == 1}
        dp_via = None
        for pin, (poly, via) in self.J1_ESCAPE.items():
            k, p = pads[pin]
            net, n = p["net"], self.nid[p["net"]]
            w = self.width(net) if net not in POWER_NETS else W_DEFAULT
            pts = [(round(jx + dx, 3), round(jy + dy, 3)) for dx, dy in poly]
            pts[0] = (p["x"] * MIL, p["y"] * MIL)          # exact pad centre (EasyEDA connectivity)
            for a, b in zip(pts, pts[1:]):
                self.paint_segment(n, 0, a, b, w)
            self.tracks.append({"net": net, "layer": 0, "w": w, "fixed": True, "pts": [[float(x), float(y)] for x, y in pts]})
            if via:
                vx, vy = round(jx + via[0], 3), round(jy + via[1], 3)
                self.vias.append({"net": net, "x": vx, "y": vy, "fixed": True})
                self.paint_via(n, vx, vy)
                self.fan[k] = (vx, vy)
                if net == "USB_DP":
                    dp_via = (vx, vy)
        k6, _ = pads["B6"]
        self.fan[k6] = dp_via                             # B6 joins A6 on top, so it shares A6's via
        for net, poly in self.J1_BOTTOM:
            n = self.nid[net]
            pts = [(round(jx + dx, 3), round(jy + dy, 3)) for dx, dy in poly]
            w = W_DEFAULT
            for a, b in zip(pts, pts[1:]):
                self.paint_segment(n, 1, a, b, w)
            self.tracks.append({"net": net, "layer": 1, "w": w, "fixed": True, "pts": [[float(x), float(y)] for x, y in pts]})

    def add_via(self, net, n, x, y):
        self.vias.append({"net": net, "x": round(float(x), 3), "y": round(float(y), 3)})
        m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= (VIA_D / 2 + PADR) ** 2
        for LL in (0, 1):
            self.own[LL][m & (self.own[LL] == -1)] = n

    def route_gnd_stubs(self, net, log):
        """GND without a track tree: every SMD GND pad gets a short stub to a via into the GND pours
        (both layers are poured GND); the ESP32 thermal pad gets vias in-pad. EasyEDA DRC then proves
        the pours connect everything."""
        n = self.nid[net]
        w = W_DEFAULT
        self._lg, self._vlg = self.legal(n, w, (0, self.H, 0, self.W))
        ok = True
        for k, p in enumerate(self.pads):
            if p["net"] != net or p["hole"]:
                continue
            layers, idx = self.pad_cells[k]
            if not len(idx[0]):
                continue
            cx, cy = p["x"] * MIL, p["y"] * MIL
            if p["ref"] == "U1" and p["pin"] == "41":
                ci, cj = self.ij(cx, cy)
                if self._lg[1, ci, cj] and not any(math.hypot(v["x"] - cx, v["y"] - cy) < VIA_D + 0.3 for v in self.vias):
                    self.add_via(net, n, cx, cy)
                continue
            L = layers[0]
            ci, cj = self.ij(cx, cy)
            m = int(3 / G)
            win = (max(0, ci - m), min(self.H, ci + m + 1), max(0, cj - m), min(self.W, cj + m + 1))
            i0, i1, j0, j1 = win
            vv = self._vlg[i0:i1, j0:j1] & self._lg[0, i0:i1, j0:j1] & self._lg[1, i0:i1, j0:j1]
            ti, tj = np.nonzero(vv)
            tgt = [(L, i + i0, j + j0) for i, j in zip(ti, tj)]
            src = [(L, i, j) for i, j in zip(*idx)]
            path = self.astar(n, w, src, tgt, win) if tgt else None
            if not path or any(q[0] != L for q in path):
                log.append(f"GND stub failed: {p['ref']}.{p['pin']}")
                ok = False
                continue
            runs, _ = self.simplify(n, w, path, win)
            pts = [(cx, cy)] + [self.xy(i, j) for _, i, j in runs[0]]
            for a, b in zip(pts, pts[1:]):
                self.paint_segment(n, L, a, b, w)
            if len(pts) > 1:
                self.tracks.append({"net": net, "layer": int(L), "w": w, "pts": [[float(x), float(y)] for x, y in pts]})
            self.add_via(net, n, *pts[-1])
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

    # ---------- rip-up and reroute support
    def win_around(self, xa, ya, xb, yb, r):
        i_lo, j_lo = self.ij(min(xa, xb) - r - G, min(ya, yb) - r - G)
        i_hi, j_hi = self.ij(max(xa, xb) + r + G, max(ya, yb) + r + G)
        i_lo, j_lo = max(0, i_lo), max(0, j_lo)
        return i_lo, i_hi + 1, j_lo, j_hi + 1

    def seg_mask(self, a, b, r):
        (xa, ya), (xb, yb) = a, b
        i0, i1, j0, j1 = self.win_around(xa, ya, xb, yb, r)
        X, Y = self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1]
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy or 1e-12
        t = np.clip(((X - xa) * dx + (Y - ya) * dy) / L2, 0, 1)
        d2 = (X - xa - t * dx) ** 2 + (Y - ya - t * dy) ** 2
        return (i0, i1, j0, j1), d2 <= r * r

    def paint_via(self, n, x, y):
        (i0, i1, j0, j1), m = self.seg_mask((x, y), (x, y), VIA_D / 2 + PADR)
        for L in (0, 1):
            sub = self.own[L, i0:i1, j0:j1]
            sub[m & (sub == -1)] = n

    def rebuild(self):
        """own = pads/keep-outs + every track and via still in the lists."""
        self.own = self.clean_own.copy()
        for t in self.tracks:
            n = self.nid[t["net"]]
            for a, b in zip(t["pts"], t["pts"][1:]):
                self.paint_segment(n, t["layer"], tuple(a), tuple(b), t["w"])
        for v in self.vias:
            self.paint_via(self.nid[v["net"]], v["x"], v["y"])

    def rip(self, nets):
        nets = set(nets)
        self.tracks = [t for t in self.tracks if t["net"] not in nets or t.get("fixed")]
        self.vias = [v for v in self.vias if v["net"] not in nets or v.get("fixed")]
        self.rebuild()

    def blockers(self, net, fixed=("GND",)):
        """Route `net` on a board holding only pads + fixed nets, then return the nets whose copper
        in the current board sits inside that ideal route's clearance zone."""
        s = self.snapshot()
        self.tracks = [t for t in s[1] if t["net"] in fixed or t.get("fixed")]
        self.vias = [v for v in s[2] if v["net"] in fixed or v.get("fixed")]
        self.rebuild()
        ok = self.route_net(net, [])
        ideal_t = [t for t in self.tracks if t["net"] == net]
        ideal_v = [v for v in self.vias if v["net"] == net]
        self.restore(s)
        n = self.nid[net]
        w = self.width(net)
        found = set()

        def collect(L, win, m):
            i0, i1, j0, j1 = win
            o = self.own[L, i0:i1, j0:j1][m]
            c = self.clean_own[L, i0:i1, j0:j1][m]
            for v in np.unique(o[(o >= 0) & (o != n) & (c == -1)]):
                found.add(self.nets[v])

        for t in ideal_t:
            r = t["w"] / 2 + CLR + 2 * G
            for a, b in zip(t["pts"], t["pts"][1:]):
                win, m = self.seg_mask(tuple(a), tuple(b), r)
                collect(t["layer"], win, m)
        for v in ideal_v:
            win, m = self.seg_mask((v["x"], v["y"]), (v["x"], v["y"]), VIA_D / 2 + CLR + 2 * G)
            for L in (0, 1):
                collect(L, win, m)
        return ok, found - set(fixed)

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
    # J2 outer pins (backlight, display rail) wrap round the ZIF before the display signals fill its middle
    first = [n for n in ("USB_DP", "USB_DN", "SW_BUCK", "FB_BUCK", "BL_K", "BL_A", "3V3_SW") if n in span]
    u1 = {p["net"] for p in b.pads if p["ref"] == "U1" and p["net"]}
    # short nets first: long nets can detour, short ones cannot (ESP32 pins are pre-escaped by fan-out)
    esc = []
    rest = sorted((n for n in b.nets if n not in first and n not in esc and n != "GND"), key=lambda n: span[n])
    return first + esc + rest + (["GND"] if "GND" in span else [])


def run(name, order=None, tries=1, max_iter=int(os.environ.get("ROUTER_ITERS", "120"))):
    base = Board(name)
    order = order or net_order(base)
    stubs = name == "mainboard" and "GND" in order
    if stubs:    # short GND stubs into the pours go first: they need local space next to each pad
        order = ["GND"] + [n for n in order if n != "GND"]
    log, failed = [], []
    t0 = time.time()
    if name == "mainboard":
        base.fanout_u1(log)
        base.fanout_j1()
        print(f"[{name}] fan-out: {len(base.fan)} ESP32 pins escaped; {[l for l in log if l.startswith('fan')]}", flush=True)
    for net in order:
        fn = base.route_gnd_stubs if (net == "GND" and stubs) else base.route_net
        if not fn(net, log):
            failed.append(net)
    print(f"[{name}] first pass: {len(failed)} failed {failed} in {time.time() - t0:.0f}s", flush=True)
    best = (base.snapshot(), list(failed), list(log))
    # rip-up and reroute: clear the nets that block a failed net's ideal path, route it, re-route them
    fixed = ("GND",) if stubs else ()
    if "GND" in failed and stubs:
        failed.remove("GND")
    ripped = {}
    unroutable = []
    queue = [n for n in failed]
    it = 0
    while queue and it < max_iter:
        it += 1
        net = queue.pop(0)
        ok_ideal, blk = base.blockers(net, fixed)
        if not ok_ideal:
            print(f"  [{it}] {net}: unroutable even on an empty board", flush=True)
            unroutable.append(net)
            continue
        # nets ripped too often lose priority: route them after the others
        blk = sorted(blk, key=lambda b: ripped.get(b, 0))
        for b in blk:
            ripped[b] = ripped.get(b, 0) + 1
        base.rip([net] + blk)
        lg = []
        bad = []
        if not base.route_net(net, lg):
            bad.append(net)
        for b in blk:
            if not base.route_net(b, lg):
                bad.append(b)
        # partially routed failures are ripped completely before they are retried
        for b in bad:
            if b not in queue:
                queue.append(b)
        nfail = len(queue)
        print(f"  [{it}] {net}: ripped {blk} -> pending {queue} ({time.time() - t0:.0f}s)", flush=True)
        if nfail < len(best[1]) - (1 if "GND" in best[1] else 0) or not queue:
            gnd = ["GND"] if "GND" in best[1] else []
            best = (base.snapshot(), gnd + list(queue), [l for l in log if l.startswith("GND")] + lg)
    failed = best[1] + [n for n in unroutable if n not in best[1]]
    print(f"[{name}] after rip-up: {len(failed)} failed {failed} in {time.time() - t0:.0f}s", flush=True)
    base.restore(best[0])
    out = {"board": name, "tracks": base.tracks, "vias": base.vias, "failed": best[1], "log": best[2],
           "rules": {"grid": G, "clearance": 0.16, "via": [VIA_D, VIA_H]}}
    (ROOT / "routing" / f"{name}_routes.json").write_text(json.dumps(out, indent=0))
    plot(base, name)
    return out


def resume(name, nets, max_iter=30):
    """Load routing/<name>_routes.json, rip the named nets and route them again (with rip-up of blockers)."""
    b = Board(name)
    prev = json.loads((ROOT / "routing" / f"{name}_routes.json").read_text())
    b.tracks = [t for t in prev["tracks"] if t["net"] in b.nid]   # nets removed from the netlist are dropped
    b.vias = [v for v in prev["vias"] if v["net"] in b.nid]
    for k, p in enumerate(b.pads):   # restore fan-out vias of the ESP32 pins
        if p["ref"] == "U1":
            for v in b.vias:
                if v.get("fixed") and v["net"] == p["net"] and any(
                        t.get("fixed") and t["pts"][0] == [p["x"] * MIL, p["y"] * MIL] and t["pts"][-1] == [v["x"], v["y"]]
                        for t in b.tracks):
                    b.fan[k] = (v["x"], v["y"])
    # nets whose old copper now clashes with a moved/new pad of another net are re-routed too
    clash = set()
    for t in b.tracks:
        if t.get("fixed"):
            continue
        n = b.nid[t["net"]]
        for a_, b_ in zip(t["pts"], t["pts"][1:]):
            (i0, i1, j0, j1), m = b.seg_mask(tuple(a_), tuple(b_), t["w"] / 2 + 0.16)
            pm = b.padmap[t["layer"], i0:i1, j0:j1][m]
            if any(b.pads[k]["net"] != t["net"] for k in set(pm[pm >= 0].tolist())):
                clash.add(t["net"])
                break
    for v in b.vias:
        if v.get("fixed"):
            continue
        (i0, i1, j0, j1), m = b.seg_mask((v["x"], v["y"]), (v["x"], v["y"]), VIA_D / 2 + 0.16)
        for L in (0, 1):
            pm = b.padmap[L, i0:i1, j0:j1][m]
            if any(b.pads[k]["net"] != v["net"] for k in set(pm[pm >= 0].tolist())):
                clash.add(v["net"])
    if clash:
        print(f"[{name}] clashing old copper: {sorted(clash)}", flush=True)
    nets = list(dict.fromkeys(list(nets) + sorted(clash - set(nets))))
    b.rebuild()
    t0 = time.time()
    queue, log, it = list(nets), [], 0
    usb = {"USB_DN", "USB_DP", "CC1", "CC2", "VBUS"}
    if usb & set(queue) and not any(t.get("fixed") and t["net"] in usb for t in b.tracks):
        queue = list(dict.fromkeys(queue + sorted(usb)))
        b.rip(queue)
        b.fanout_j1()
        b.rebuild()
    b.rip(queue)
    pending = []
    for n in queue:
        if not b.route_net(n, log):
            pending.append(n)
    print(f"[{name}] resume: failed {pending} ({time.time() - t0:.0f}s)", flush=True)
    while pending and it < max_iter:
        it += 1
        net = pending.pop(0)
        ok_ideal, blk = b.blockers(net, () if net == "GND" else ("GND",))
        if not ok_ideal:
            print(f"  [{it}] {net}: unroutable even on an empty board", flush=True)
            pending.append(net)
            break
        b.rip([net] + list(blk))
        for n in [net] + sorted(blk):
            if not b.route_net(n, log) and n not in pending:
                pending.append(n)
        print(f"  [{it}] {net}: ripped {sorted(blk)} -> pending {pending} ({time.time() - t0:.0f}s)", flush=True)
    out = {"board": name, "tracks": b.tracks, "vias": b.vias, "failed": pending, "log": log,
           "rules": {"grid": G, "clearance": 0.16, "via": [VIA_D, VIA_H]}}
    (ROOT / "routing" / f"{name}_routes.json").write_text(json.dumps(out, indent=0))
    plot(b, name)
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
    if len(sys.argv) > 2 and sys.argv[1] == "--resume":     # router.py --resume mainboard NET [NET ...]
        r = resume(sys.argv[2], sys.argv[3:])
        print(sys.argv[2], "tracks", len(r["tracks"]), "vias", len(r["vias"]), "failed", r["failed"])
        sys.exit(0)
    for nm in sys.argv[1:] or ["cover", "mainboard"]:
        r = run(nm)
        print(nm, "tracks", len(r["tracks"]), "vias", len(r["vias"]), "failed", r["failed"])
