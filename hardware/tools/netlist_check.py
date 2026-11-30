"""Netlist sanity check (Stage 2 step 6).

Parses the Protel2 netlists exported from EasyEDA Pro and checks them against
  (a) the design source of truth (hardware/netlist/design.py), net by net;
  (b) PROJECT_SPEC.md §3 GPIO allocation, typed in here independently;
  (c) power-net integrity: no two supply nets merged, no 2-terminal part with
      both pins on one net, every IC supply pin on the right rail;
  (d) hinge FFC pin-out: main pin k <-> cover pin 17-k carry the same signal.
Exit code 0 = all checks pass.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import design  # noqa: E402

# PROJECT_SPEC.md §3 (rev C.2): GPIO -> net
SPEC_GPIO = {
    "IO0": "TFT_CS", "IO1": "VBAT_SENSE", "IO2": "COL0", "IO4": "COL1", "IO5": "COL2",
    "IO6": "COL3", "IO7": "COL4", "IO3": "LID",
    "IO8": "ROW0", "IO9": "ROW1", "IO10": "ROW2", "IO11": "ROW3", "IO12": "ROW4",
    "IO13": "TFT_SCK", "IO14": "TFT_MOSI", "IO15": "TFT_DC", "IO16": "TFT_RST",
    "IO17": "PWM_BL", "IO18": "EN_3V3_SW_N", "IO21": "PWM_DOME",
    "IO35": "AUD_AH", "IO36": "AUD_AL", "IO37": "AUD_BH", "IO38": "AUD_BL",
    "IO39": "LED_R", "IO40": "LED_Y", "IO41": "LED_G", "IO42": "LED_DOTS",
    "IO45": "LED_WINDOW", "IO47": "LED_COVER",
    "TXD0": "UART_TX", "RXD0": "UART_RX", "IO46": "TP_IO46", "IO48": "TFT_TE",
    "IO19": "USB_DN", "IO20": "USB_DP",
    "3V3": "3V3", "GND": "GND", "EN": "EN_ESP",
}
SUPPLY_NETS = {"GND", "3V3", "3V3_SW", "VIN_SYS", "VBAT_RAW", "VBUS"}
IC_SUPPLY = {  # ref.pin -> rail
    "U2.VIN": "VIN_SYS", "U2.GND": "GND", "U2.VOS": "3V3", "U2.EN": "VIN_SYS",
    "Q1.D": "VBAT_RAW", "Q1.S": "VIN_SYS", "Q2.S": "3V3", "Q2.D": "3V3_SW",
    "Q5.S": "3V3", "Q6.S": "3V3", "Q3.S": "GND", "Q4.S": "GND",
    "D1.A": "VBUS", "D1.K": "VIN_SYS",
}


def parse_protel(path):
    """-> (parts {ref: {pin_number: pin_name}}, nets {name: set('REF-pin')})"""
    txt = path.read_text(encoding="utf-8", errors="replace").replace("\r", "")
    parts = {m.group(1): {} for m in re.finditer(r"\[\nDESIGNATOR\n([^\n]+)\n", txt)}
    ptype = dict(re.findall(r"\[\nDESIGNATOR\n([^\n]+)\nFOOTPRINT\n[^\n]*\nPARTTYPE\n([^\n]+)\n", txt))
    nets = {}
    for block in re.findall(r"\(\n(.*?)\n\)", txt, re.S):
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        name, members = lines[0], lines[1:]
        pins = set()
        for m in members:
            # member line: "<REF>-<pin> <PARTTYPE>-<pinname> <Type>"; PARTTYPE may contain spaces
            tok, rest = m.split(None, 1)
            ref, pin = tok.rsplit("-", 1)
            pins.add(f"{ref}-{pin}")
            body = rest.rsplit(None, 1)[0] if len(rest.split()) > 1 else rest
            pt = ptype.get(ref, "")
            pname = body[len(pt) + 1:] if pt and body.startswith(pt + "-") else body.rsplit("-", 1)[-1]
            parts.setdefault(ref, {})[pin] = pname
        nets[name] = pins
    return parts, nets


def expected(parts_src, parsed_parts):
    """Expand design.py pin keys (number or name) to 'REF-number' using the parsed pin names."""
    nets = {}
    for p in parts_src:
        names = parsed_parts.get(p["ref"], {})
        for key, net in p["pins"].items():
            if not net:
                continue
            numbers = [n for n, nm in names.items() if n == key] or [n for n, nm in names.items() if nm == key]
            if not numbers:
                raise SystemExit(f"design pin {p['ref']}.{key} not found in EDA netlist")
            for n in numbers:
                nets.setdefault(net, set()).add(f"{p['ref']}-{n}")
    return nets


def check(board, parts_src, netfile, problems):
    parts, nets = parse_protel(netfile)
    exp = expected(parts_src, parts)
    # (a) exact net comparison
    for name in sorted(set(exp) | set(nets)):
        if exp.get(name) != nets.get(name):
            problems.append(f"[{board}] net {name}: design {sorted(exp.get(name, []))} != EDA {sorted(nets.get(name, []))}")
    refs_src = {p["ref"] for p in parts_src}
    if refs_src != set(parts):
        problems.append(f"[{board}] part set differs: {sorted(refs_src ^ set(parts))}")
    pin_net = {pin: n for n, ps in nets.items() for pin in ps}
    # every pin of every part is on some net (no unconnected pins)
    for ref, pins in parts.items():
        for num in pins:
            if f"{ref}-{num}" not in pin_net:
                problems.append(f"[{board}] unconnected pin {ref}-{num}")
    # (c) no 2-terminal part shorted (both pins on one net)
    for ref, pins in parts.items():
        if len(pins) == 2 and ref[0] in "RCLD":
            a, b = (pin_net.get(f"{ref}-{n}") for n in pins)
            if a == b:
                problems.append(f"[{board}] {ref} has both pins on {a}")
    # supply nets must stay distinct and exist
    for s in SUPPLY_NETS:
        if board == "mainboard" and s not in nets:
            problems.append(f"[{board}] supply net {s} missing")
    return parts, nets, pin_net


def main():
    problems = []
    mp, mn, mpin = check("mainboard", design.MAIN, ROOT / "netlist" / "mainboard_eda.net", problems)
    cp, cn, cpin = check("cover", design.COVER, ROOT / "netlist" / "cover_eda.net", problems)
    # (b) ESP32 GPIO map vs spec
    u1 = mp.get("U1", {})
    seen = set()
    for num, pname in u1.items():
        net = mpin.get(f"U1-{num}")
        want = SPEC_GPIO.get(pname)
        seen.add(pname)
        if want is None:
            problems.append(f"U1 pin {num} ({pname}) not in spec table")
        elif net != want:
            problems.append(f"U1 {pname}: netlist {net} != spec {want}")
    for g in SPEC_GPIO:
        if g not in seen:
            problems.append(f"spec GPIO {g} not found on U1")
    # IC supply pins
    for key, rail in IC_SUPPLY.items():
        ref, pin = key.split(".")
        nums = [n for n, nm in mp.get(ref, {}).items() if nm == pin or n == pin]
        for n in nums:
            if mpin.get(f"{ref}-{n}") != rail:
                problems.append(f"{key} on {mpin.get(f'{ref}-{n}')} (expected {rail})")
    # (d) hinge FFC mirror
    for k in range(1, 17):
        a, b = mpin.get(f"J3-{k}"), cpin.get(f"J4-{17 - k}")
        if a != b:
            problems.append(f"hinge J3-{k} ({a}) != J4-{17 - k} ({b})")
    print(f"mainboard: {len(mp)} parts, {len(mn)} nets | cover: {len(cp)} parts, {len(cn)} nets")
    print(f"ESP32 pins checked: {len(u1)}; supply nets: {sorted(SUPPLY_NETS)}; hinge pins: 16")
    if problems:
        print("FAIL")
        for p in problems:
            print(" -", p)
        return 1
    print("PASS: nets match design, GPIOs match spec §3, no shorted/merged supply nets, no unconnected pins, hinge mirror OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
