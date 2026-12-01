"""Convert EasyEDA's BOM / pick-and-place exports (UTF-16, TAB) into JLCPCB's PCBA upload format.

JLC BOM columns:  Comment, Designator, Footprint, LCSC
JLC CPL columns:  Designator, Mid X, Mid Y, Layer, Rotation
Parts with "Add into BOM = no" (THT wire pads, debug pads) are dropped from both files.
Usage: python tools/jlc_files.py mainboard cover
"""
import csv
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "netlist"))
import design  # noqa: E402

NOT_PLACED = {"mainboard": {p["ref"] for p in design.MAIN if p.get("bom") is False},
              "cover": {p["ref"] for p in design.COVER if p.get("bom") is False}}


def read_tsv(path):
    raw = path.read_bytes()
    txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(txt), delimiter="\t" if "\t" in txt.splitlines()[0] else ","))
    head = [h.strip() for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if any(c.strip() for c in r)]


def col(row, *names):
    for n in names:
        for k, v in row.items():
            if k.lower() == n.lower():
                return v.strip()
    return ""


def main(board):
    d = ROOT / board
    bom = read_tsv(d / f"{board}_bom_eda.csv")
    cpl = read_tsv(d / f"{board}_cpl_eda.csv")
    skip = NOT_PLACED[board]
    with open(d / f"{board}_bom_jlc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        n = 0
        for r in bom:
            refs = [x.strip() for x in col(r, "Designator").split(",") if x.strip() and x.strip() not in skip]
            if not refs:
                continue
            w.writerow([col(r, "Name", "Comment", "Value"), ",".join(refs), col(r, "Footprint"),
                        col(r, "Supplier Part", "LCSC", "LCSC Part")])
            n += len(refs)
    with open(d / f"{board}_cpl_jlc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        m = 0
        for r in cpl:
            ref = col(r, "Designator")
            if not ref or ref in skip:
                continue
            layer = col(r, "Layer").lower()
            w.writerow([ref, col(r, "Mid X", "Center-X(mm)", "Center-X"), col(r, "Mid Y", "Center-Y(mm)", "Center-Y"),
                        "Top" if layer.startswith("t") or layer == "1" else "Bottom", col(r, "Rotation")])
            m += 1
    print(f"{board}: BOM {n} placements, CPL {m} rows (skipped {sorted(skip)})")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["mainboard", "cover"]:
        main(b)
