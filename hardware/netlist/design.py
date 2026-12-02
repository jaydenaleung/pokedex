"""Single source of truth for both schematics (rev C.2).

Each part: ref, LCSC id, value, pin -> net map (pin number or pin name as key),
optional bom=False for parts JLC must not place (THT wire pads, debug header).
`python design.py` writes mainboard.json / cover.json and the EasyEDA generator
scripts in ../eda_scripts/.

Net names match PROJECT_SPEC.md §3 (GPIO map) and §3.2 (hinge FFC).
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent

# ---- JLC parts (class checked 2026-11-30, see ../PART_SELECTION.md) ----------
ESP32 = "C2913199"      # ESP32-S3-WROOM-1-N16                 Extended
BUCK = "C5219301"       # TPS629210DRLR                        Extended
IND = "C135262"         # SMNR4020-2.2UH                       Extended
USBC = "C165948"        # TYPE-C-31-M-12 (symbol pins == footprint pads)  Extended
ZIF16 = "C19191130"     # ZX-0.5FPC-2H-HFJ16P 16P 0.5 mm dual-contact flip-top  Extended
TACT = "C318884"        # TS-1187A-B-A-B (A-B and C-D tied)    Basic
NMOS = "C20917"         # AO3400A                              Basic
PMOS = "C15127"         # AO3401A                              Basic
NSMALL = "C8545"        # 2N7002                               Basic
SS14 = "C2480"          # SS14                                 Basic
LED_RED = "C2286"       # KT-0603R                             Basic
LED_WHITE = "C2290"     # KT-0603W (behind the translucent-blue dome)  Basic
LED_YEL = "C2296"       # KT-0805Y (pins '+' / '-')            Basic
LED_GRN = "C2297"       # KT-0805G                             Basic
HDR2 = "C32713268"      # 1x2 2.54 mm header footprint, used as THT wire pads (not placed)
HDR6 = "C32713272"      # 1x6 2.54 mm header footprint, debug pads (not placed)
R = {"2R2": "C22939", "100R": "C22775", "330R": "C23138", "1k": "C21190",
     "5k1": "C23186", "10k": "C25804", "22R1206": "C17958", "100k": "C25803", "220k": "C22961",
     "470k": "C23178", "1M": "C22935"}
C = {"100n": "C14663", "1u": "C15849", "10u": "C19702", "22u": "C45783"}

NC = None  # explicit no-connect


def res(ref, val, a, b):
    return {"ref": ref, "lcsc": R[val], "value": val, "pins": {"1": a, "2": b}}


def cap(ref, val, a, b="GND"):
    return {"ref": ref, "lcsc": C[val], "value": val, "pins": {"1": a, "2": b}}


def led(ref, lcsc, anode, cathode="GND"):
    if lcsc == LED_YEL:
        return {"ref": ref, "lcsc": lcsc, "pins": {"1": anode, "2": cathode}}
    return {"ref": ref, "lcsc": lcsc, "pins": {"A": anode, "K": cathode}}


def fet(ref, lcsc, g, d, s):
    return {"ref": ref, "lcsc": lcsc, "pins": {"G": g, "D": d, "S": s}}


def key(ref, label, row, col):
    # A-B tied, C-D tied (XKB drawing); press joins the pairs.
    return {"ref": ref, "lcsc": TACT, "value": label,
            "pins": {"1": row, "2": row, "3": col, "4": col}}


# ---------------------------------------------------------------- MAINBOARD
ESP_PINS = {   # rev C.3: assigned by tools/pin_assign.py so every net leaves the module on the side facing it
    "GND": "GND", "3V3": "3V3", "EN": "EN_ESP",
    "IO0": "COL4", "IO1": "LED_G", "IO2": "VBAT_SENSE", "IO3": "COL1",
    "IO4": "PWM_DOME", "IO5": "LED_DOTS", "IO6": "LED_R", "IO7": "LED_Y",
    "IO8": "LID", "IO9": "AUD_AL", "IO10": "COL2", "IO11": "AUD_AH", "IO12": "ROW3",
    "IO13": "ROW2", "IO14": "AUD_BL", "IO15": "TP_IO15", "IO16": "ROW4",
    "IO17": "COL3", "IO18": "COL0", "IO19": "USB_DN", "IO20": "USB_DP",
    "IO21": "AUD_BH",
    "IO35": "EN_3V3_SW_N", "IO36": "PWM_BL", "IO37": "TFT_TE", "IO38": "TFT_MOSI",
    "IO39": "TFT_DC", "IO40": "TFT_SCK", "IO41": "TFT_CS", "IO42": "TFT_RST",
    "IO45": "LED_COVER", "IO46": "LED_WINDOW", "IO47": "ROW1", "IO48": "ROW0",
    "TXD0": "UART_TX", "RXD0": "UART_RX",
}

# Hinge FFC, mainboard side (16-pin). Cover side is mirrored: cover pin k = main pin 17-k
# (Type-A FFC between two identical ZIFs facing each other across the hinge).
HINGE_MAIN = {1: "GND", 2: "GND", 3: "ROW0", 4: "ROW1", 5: "ROW2",
              6: "COL0", 7: "COL1", 8: "COL2", 9: "COL3", 10: "COL4",
              11: "LED_COVER", 12: "GND", 13: "GND", 14: "GND", 15: "GND", 16: "GND"}  # spares grounded (shield)

# Display: HS HS24CG003-ARX (LCSC C5329583), 2.4" IPS ST7789T3, 16-pin 1.0 mm FPC (datasheet §6).
# Pins 3-6 are the resistive touch films (unused): grounded with the panel GND pins.
TFT_FPC = {1: "GND", 2: "GND", 3: "GND", 4: "GND", 5: "GND", 6: "GND", 7: "GND", 8: "3V3_SW",
           9: "TFT_MOSI", 10: "TFT_DC", 11: "TFT_SCK", 12: "TFT_CS", 13: "TFT_RST", 14: "TFT_TE",
           15: "BL_K", 16: "BL_A"}
FPC10 = "C2915496"      # HDGC 1.0-B-16PWB 16P 1.0 mm dual-contact right-angle SMD   Extended


def zif(ref, mapping):
    pins = {str(k): v for k, v in mapping.items()}
    pins["17"] = "GND"
    pins["18"] = "GND"
    return {"ref": ref, "lcsc": ZIF16, "pins": pins}


MAIN = [
    # --- MCU
    {"ref": "U1", "lcsc": ESP32, "pins": ESP_PINS, "group": "mcu"},
    cap("C6", "10u", "3V3"), cap("C7", "100n", "3V3"),
    res("R7", "10k", "3V3", "EN_ESP"), cap("C8", "1u", "EN_ESP"),
    res("R8", "10k", "3V3", "COL4"),        # GPIO0 strap pull-up (COL4 sits on GPIO0)
    key("SW10", "BOOT", "COL4", "GND"),
    {"ref": "J5", "lcsc": HDR6, "bom": False, "value": "DEBUG",
     "pins": {"1": "GND", "2": "3V3", "3": "UART_TX", "4": "UART_RX", "5": "COL4", "6": "TP_IO15"}},   # 5 = GPIO0/BOOT
    # --- power input
    {"ref": "J6", "lcsc": HDR2, "bom": False, "value": "BAT", "pins": {"1": "VBAT_RAW", "2": "GND"}},
    fet("Q1", PMOS, "QG1", "VBAT_RAW", "VIN_SYS"),
    res("R3", "10k", "VBUS", "QG1"), res("R4", "100k", "QG1", "GND"),
    {"ref": "D1", "lcsc": SS14, "pins": {"A": "VBUS", "K": "VIN_SYS"}},
    cap("C5", "1u", "VBUS"),
    # --- buck 3.3 V (TPS629210: MODE=GND -> ext FB, auto PFM/PWM, AEE; VFB 0.6 V)
    {"ref": "U2", "lcsc": BUCK, "pins": {"FB/VSET": "FB_BUCK", "PG": "GND", "VOS": "3V3",
                                         "SW": "SW_BUCK", "GND": "GND", "VIN": "VIN_SYS",
                                         "EN": "VIN_SYS", "MODE/S-CONF": "GND"}},
    {"ref": "L1", "lcsc": IND, "value": "2.2uH", "pins": {"1": "SW_BUCK", "2": "3V3"}},
    res("R1", "1M", "3V3", "FB_BUCK"), res("R2", "220k", "FB_BUCK", "GND"),  # 0.6*(1+1000/220)=3.327 V
    cap("C1", "22u", "VIN_SYS"), cap("C2", "22u", "VIN_SYS"),
    cap("C3", "22u", "3V3"), cap("C4", "22u", "3V3"),
    # --- battery sense
    res("R9", "1M", "VIN_SYS", "VBAT_SENSE"), res("R10", "470k", "VBAT_SENSE", "GND"),
    cap("C9", "100n", "VBAT_SENSE"),
    # --- USB-C (data only)
    {"ref": "J1", "lcsc": USBC, "pins": {"A1B12": "GND", "B1A12": "GND",
                                         "1": "GND", "2": "GND", "3": "GND", "4": "GND",
                                         "A4B9": "VBUS", "B4A9": "VBUS",
                                         "A5": "CC1", "B5": "CC2",
                                         "A6": "USB_DP", "B6": "USB_DP",
                                         "A7": "USB_DN", "B7": "USB_DN",
                                         "A8": "USB_SBU1", "B8": "USB_SBU2"}},  # SBU unused: one stub net each (a tie had to cross the 0.5 mm pad row)
    res("R5", "5k1", "CC1", "GND"), res("R6", "5k1", "CC2", "GND"),
    # --- switched rail for the display
    fet("Q2", PMOS, "EN_3V3_SW_N", "3V3_SW", "3V3"),
    res("R11", "100k", "3V3", "EN_3V3_SW_N"),
    cap("C10", "10u", "3V3_SW"), cap("C11", "100n", "3V3_SW"),
    # --- display + backlight
    # J2 sits at 90 deg with its opening toward the panel's right edge: connector pin 1 is at the bottom,
    # where the folded tail brings panel pin 16 -> connector pin k = panel pin 17 - k
    {"ref": "J2", "lcsc": FPC10, "pins": {str(17 - k): v for k, v in TFT_FPC.items()}},
    # Backlight: TTH028BVS-01 = 4 LEDs in parallel, Vf 3.2 V @ 20 mA each (datasheet) -> too little headroom
    # from 3.3 V. Fed from VIN_SYS (3.6-6.4 V) through 22 R / 1206 (0.25 W); firmware scales the PWM duty
    # with the measured battery voltage so the average current stays <= 70 mA.
    res("R12", "22R1206", "VIN_SYS", "BL_MID"),   # 2 x 22 R in series: peak <= 80 mA (panel abs. max) on fresh cells
    res("R29", "22R1206", "BL_MID", "BL_A"),
    fet("Q7", NMOS, "PWM_BL", "BL_K", "GND"),
    res("R13", "100k", "PWM_BL", "GND"),
    # --- hinge FFC
    zif("J3", HINGE_MAIN),
    # --- H-bridge audio (P-gate pull-ups, N-gate pull-downs: bridge OFF at reset)
    fet("Q5", PMOS, "AUD_AH", "SPK_A", "3V3"),
    fet("Q3", NMOS, "AUD_AL", "SPK_A", "GND"),
    fet("Q6", PMOS, "AUD_BH", "SPK_B", "3V3"),
    fet("Q4", NMOS, "AUD_BL", "SPK_B", "GND"),
    res("R14", "100k", "3V3", "AUD_AH"), res("R15", "100k", "AUD_AL", "GND"),
    res("R16", "100k", "3V3", "AUD_BH"), res("R17", "100k", "AUD_BL", "GND"),
    cap("C12", "22u", "3V3"),
    {"ref": "J7", "lcsc": HDR2, "bom": False, "value": "SPK", "pins": {"1": "SPK_A", "2": "SPK_B"}},
    # --- dome (2 x white behind blue dome, low-side 2N7002)
    res("R18", "100R", "3V3", "DOME_A1"), led("D2", LED_WHITE, "DOME_A1", "DOME_K"),
    res("R19", "100R", "3V3", "DOME_A2"), led("D3", LED_WHITE, "DOME_A2", "DOME_K"),
    fet("Q8", NSMALL, "PWM_DOME", "DOME_K", "GND"),
    res("R20", "100k", "PWM_DOME", "GND"),
    # --- status lights
    res("R21", "330R", "LED_R", "LR_A"), led("D4", LED_RED, "LR_A"),
    res("R22", "330R", "LED_Y", "LY_A"), led("D5", LED_YEL, "LY_A"),
    res("R23", "100R", "LED_G", "LG_A"), led("D6", LED_GRN, "LG_A"),
    res("R24", "330R", "LED_DOTS", "DOT1_A"), led("D7", LED_RED, "DOT1_A"),
    res("R25", "330R", "LED_DOTS", "DOT2_A"), led("D8", LED_RED, "DOT2_A"),
    res("R26", "100R", "LED_WINDOW", "WIN1_A"), led("D9", LED_GRN, "WIN1_A"),
    res("R27", "100R", "LED_WINDOW", "WIN2_A"), led("D10", LED_GRN, "WIN2_A"),
    # --- main-body keys (matrix R3/R4) + lid
    key("SW1", "UP", "ROW3", "COL0"), key("SW2", "DOWN", "ROW3", "COL1"),
    key("SW3", "LEFT", "ROW3", "COL2"), key("SW4", "RIGHT", "ROW3", "COL3"),
    key("SW5", "A", "ROW4", "COL0"), key("SW6", "VOICE", "ROW4", "COL1"),
    key("SW7", "REG", "ROW4", "COL2"), key("SW8", "MENU", "ROW4", "COL3"),
    key("SW9", "LID", "LID", "GND"),
    res("R28", "1M", "3V3", "LID"),
]

# ---------------------------------------------------------------- COVER
HINGE_COVER = {17 - k: v for k, v in HINGE_MAIN.items()}
COVER_KEYS = [  # (label, row, col)
    ("1", 0, 0), ("2", 0, 1), ("3", 0, 2), ("4", 0, 3), ("5", 0, 4),
    ("6", 1, 0), ("7", 1, 1), ("8", 1, 2), ("9", 1, 3), ("0", 1, 4),
    ("BACK", 2, 0), ("OK", 2, 1), ("MODE", 2, 2), ("SEARCH", 2, 3),
]
COVER = [zif("J4", HINGE_COVER),
         res("R1", "330R", "LED_COVER", "LCOV_A"), led("D1", LED_YEL, "LCOV_A")]
COVER += [key(f"SW{i + 1}", lab, f"ROW{r}", f"COL{c}") for i, (lab, r, c) in enumerate(COVER_KEYS)]


# ---------------------------------------------------------------- placement
def place(parts, size=(1655, 1170), cell=(150, 120)):
    """Grid placement in schematic units (10 mil) inside the sheet.
    Tall parts (MCU, connectors) get their own column so their pin stubs never
    land on another part's pin; small parts go in a grid to the right."""
    big = {"U1": 450, "J1": 250, "J2": 220, "J3": 220, "J4": 220}
    x0, y0 = 150, size[1] - 150
    bx = x0
    out = []
    for p in parts:
        if p["ref"] in big:
            out.append(dict(p, x=bx + big[p["ref"]] // 2, y=y0 - 280))
            bx += big[p["ref"]]
    gx0 = bx + 80
    cols = max(1, (size[0] - gx0 - 150) // cell[0] + 1)
    i = 0
    for p in parts:
        if p["ref"] in big:
            continue
        col, row = i % cols, i // cols
        out.append(dict(p, x=gx0 + col * cell[0], y=y0 - row * cell[1]))
        i += 1
    return out


def nets_of(parts):
    nets = {}
    for p in parts:
        for pin, n in p["pins"].items():
            if n:
                nets.setdefault(n, []).append(f'{p["ref"]}.{pin}')
    return nets


def emit(name, parts, page_uuid, size):
    parts = place(parts, size)
    data = {"page": page_uuid, "size": size, "parts": parts}
    (HERE / f"{name}.json").write_text(json.dumps(data, indent=1))
    gen = (HERE.parent / "eda_scripts" / "sch_build.js").read_text()
    (HERE.parent / "eda_scripts" / f"sch_build_{name}.js").write_text(
        "const DATA = " + json.dumps(data) + ";\n" + gen)
    return parts


if __name__ == "__main__":
    emit("mainboard", MAIN, "ecfefe8b7eb75242", (2340, 1655))   # A2
    emit("cover", COVER, "b84a3bdef2fc6c2b", (1655, 1170))      # A3
    for nm, ps in (("mainboard", MAIN), ("cover", COVER)):
        n = nets_of(ps)
        single = [k for k, v in n.items() if len(v) < 2]
        print(nm, len(ps), "parts,", len(n), "nets; single-pin nets:", single)
