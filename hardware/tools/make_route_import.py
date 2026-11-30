"""Build eda_scripts/pcb_import_routes_<board>.js from routing/<board>_routes.json + netlist/layout.json."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
body = (ROOT / "eda_scripts" / "pcb_import_routes.js").read_text()
L = json.loads((ROOT / "netlist" / "layout.json").read_text())
for name in sys.argv[1:]:
    R = json.loads((ROOT / "routing" / f"{name}_routes.json").read_text())
    R = {"tracks": R["tracks"], "vias": R["vias"]}
    B = {"pcb": L[name]["pcb"], "outline": L[name]["outline"]}
    out = ROOT / "eda_scripts" / f"pcb_import_routes_{name}.js"
    out.write_text("const R = " + json.dumps(R) + ";\nconst B = " + json.dumps(B) + ";\n" + body)
    print(out, out.stat().st_size)
