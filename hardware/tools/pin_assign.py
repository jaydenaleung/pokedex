"""ESP32-S3-WROOM-1 GPIO assignment that minimises escape crossings (simulated annealing).

Each net is modelled as one straight segment from its module pin to the nearest pad of the net.
Cost = total length + 15 x pairwise crossings + 25 x segments that cut through the module body.
Hard rules (PROJECT_SPEC.md §3):
  * COL0..4 and LID on RTC GPIOs (0..21): ext1 deep-sleep wake. Rows only need digital pad hold.
  * VBAT_SENSE on ADC1 (GPIO1..10).
  * GPIO45 / GPIO46 (straps, must read low at reset): only nets with a pull-down or an LED to GND.
  * GPIO0 (strap, must read high): a net with a pull-up; it also carries R8 (10 k pull-up) and BOOT.
  * USB (19/20) and UART0 (TXD0/RXD0) are fixed.
Prints the assignment; `--write` updates netlist/design.py ESP_PINS.
"""
import json, math, pathlib, random, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIL = 0.0254
MOD_PINS = {1: "GND", 2: "3V3", 3: "EN", 4: "IO4", 5: "IO5", 6: "IO6", 7: "IO7", 8: "IO15", 9: "IO16",
            10: "IO17", 11: "IO18", 12: "IO8", 13: "IO19", 14: "IO20", 15: "IO3", 16: "IO46", 17: "IO9",
            18: "IO10", 19: "IO11", 20: "IO12", 21: "IO13", 22: "IO14", 23: "IO21", 24: "IO47", 25: "IO48",
            26: "IO45", 27: "IO0", 28: "IO35", 29: "IO36", 30: "IO37", 31: "IO38", 32: "IO39", 33: "IO40",
            34: "IO41", 35: "IO42", 36: "RXD0", 37: "TXD0", 38: "IO2", 39: "IO1", 40: "GND"}
FIXED = {"IO19": "USB_DN", "IO20": "USB_DP", "TXD0": "UART_TX", "RXD0": "UART_RX"}
COLS = {f"COL{k}" for k in range(5)}
RTC = {f"IO{k}" for k in range(22)}
ADC1 = {f"IO{k}" for k in range(1, 11)}
LOW_OK = {"LED_WINDOW", "LED_R", "LED_Y", "LED_G", "LED_DOTS", "LED_COVER", "PWM_DOME", "PWM_BL", "AUD_AL", "AUD_BL"}
HIGH_OK = COLS | {"TFT_CS", "AUD_AH", "AUD_BH"}   # not LID: lid closed at reset would select download mode
# parts moved together with this assignment (mm): ref -> new centre
MOVES = {"SW10": (39.5, 57.5), "R9": (44.5, 89.5), "R10": (44.5, 86.3), "C9": (47.0, 86.3), "J5": (52.0, 95.0)}


def allowed(net, gpio):
    if gpio in ("IO45", "IO46") and net not in LOW_OK:
        return False
    if gpio == "IO0" and net not in HIGH_OK:
        return False
    if (net in COLS or net == "LID") and gpio not in RTC:
        return False
    if net == "VBAT_SENSE" and gpio not in ADC1:
        return False
    return True


def seg_cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def main():
    pads = json.loads((ROOT / "routing" / "mainboard_pads.json").read_text())["pads"]
    comps = {}
    for p in pads:
        comps.setdefault(p["ref"], []).append(p)
    pos = {}
    for ref, ps in comps.items():
        cx = sum(p["x"] for p in ps) / len(ps) * MIL
        cy = sum(p["y"] for p in ps) / len(ps) * MIL
        dx, dy = (MOVES[ref][0] - cx, MOVES[ref][1] - cy) if ref in MOVES else (0, 0)
        for p in ps:
            pos[(ref, p["pin"])] = (p["x"] * MIL + dx, p["y"] * MIL + dy)
    u1 = {int(p["pin"]): pos[("U1", p["pin"])] for p in pads if p["ref"] == "U1" and p["pin"].isdigit()}
    gpio_xy = {MOD_PINS[k]: u1[k] for k in u1 if MOD_PINS.get(k, "GND") not in ("GND", "3V3", "EN")}
    u1net = {p["pin"]: p["net"] for p in pads if p["ref"] == "U1"}
    old = {MOD_PINS[int(k)]: n for k, n in u1net.items() if k.isdigit() and MOD_PINS.get(int(k)) in gpio_xy}
    boot_net = old["IO0"]
    dest = {}
    for p in pads:
        if p["ref"] == "U1" or not p["net"] or p["net"] in ("GND", "3V3"):
            continue
        n = p["net"]
        if (p["ref"] in ("SW10", "R8")) and n == boot_net:
            n = "@BOOT"          # follows whatever net lands on GPIO0
        if p["ref"] == "J5" and p["pin"] in ("5", "6"):
            continue             # J5 pin 5 becomes the GPIO0 net, pin 6 GND
        dest.setdefault(n, []).append(pos[(p["ref"], p["pin"])])
    nets = sorted(n for n in set(old.values()) if n not in FIXED.values() and n != "TP_IO46")
    gpios = sorted(g for g in gpio_xy if g not in FIXED)
    ux0, ux1, uy0, uy1 = 22.3, 39.8, 67.1, 92.6

    def through(a, b):
        for t in [k / 20 for k in range(1, 20)]:
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if ux0 + 0.5 < x < ux1 - 0.5 and uy0 + 0.5 < y < uy1:
                return True
        return False

    def segs(assign):
        out = []
        for g, n in list(assign.items()) + list(FIXED.items()):
            a = gpio_xy[g]
            ds = list(dest.get(n, []))
            if g == "IO0":
                ds += dest["@BOOT"]
            if not ds:
                continue
            b = min(ds, key=lambda q: math.dist(a, q))
            out.append((n, a, b))
        return out

    def cost(assign):
        s = segs(assign)
        c = sum(math.dist(a, b) + (25 if through(a, b) else 0) for _, a, b in s)
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                if seg_cross(s[i][1], s[i][2], s[j][1], s[j][2]):
                    c += 15
        return c

    # random valid start
    rng = random.Random(1)
    best_assign, best_cost = None, 1e18
    for restart in range(6):
        for _ in range(10000):
            gl = gpios[:]
            rng.shuffle(gl)
            assign = {}
            okk = True
            for n in sorted(nets, key=lambda n: (n not in COLS and n not in ("LID", "VBAT_SENSE")), reverse=False):
                g = next((g for g in gl if g not in assign and allowed(n, g)), None)
                if g is None:
                    okk = False
                    break
                assign[g] = n
            if okk:
                break
        cur = cost(assign)
        T = 40.0
        for it in range(25000):
            g1, g2 = rng.sample(gpios, 2)
            n1, n2 = assign.get(g1), assign.get(g2)
            if (n1 and not allowed(n1, g2)) or (n2 and not allowed(n2, g1)):
                continue
            new = dict(assign)
            new.pop(g1, None)
            new.pop(g2, None)
            if n1:
                new[g2] = n1
            if n2:
                new[g1] = n2
            c = cost(new)
            if c < cur or rng.random() < math.exp((cur - c) / T):
                assign, cur = new, c
            T = max(0.5, T * 0.9997)
        print(f"restart {restart}: cost {cur:.0f}", flush=True)
        if cur < best_cost:
            best_assign, best_cost = assign, cur
    s = segs(best_assign)
    nx = sum(1 for i in range(len(s)) for j in range(i + 1, len(s)) if seg_cross(s[i][1], s[i][2], s[j][1], s[j][2]))
    print(f"old cost {cost({g: n for g, n in old.items() if g not in FIXED and n != 'TP_IO46'}):.0f}  new cost {best_cost:.0f}  crossings {nx}")
    for g in sorted(best_assign, key=lambda g: int(re.sub(r'\D', '', g) or 0)):
        print(f"  {g:5s} {best_assign[g]:12s} (was {old.get(g)})")
    json.dump(best_assign, open(ROOT / "netlist" / "pin_assign.json", "w"), indent=1)


if __name__ == "__main__":
    main()
