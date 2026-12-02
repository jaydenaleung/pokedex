"""Board placement (rev C.2) — single source for the EasyEDA layout scripts and PCB_DIMENSIONS.json.

Coordinates in mm, PROJECT_SPEC §5 frame: origin = main body front-face bottom-left,
X right, Y up (cover: X = 0 at the hinge edge, cover open, Y = 0 at cover bottom).
Rotation in degrees CCW, as EasyEDA applies it to the library footprint.

Footprint facts used (from lib_Footprint.getGeometry):
* ZIF C19191130 is a back-flip type: the cable enters on the signal-pad side (+Y at rot 0).
  rot 270 -> cable from +X (toward the hinge); rot 90 -> cable from -X.
* USB-C C165948: mouth at -Y at rot 0 (pads at +Y). rot 270 -> mouth faces -X (left wall).
  Body extends 5.22 mm from the origin toward the mouth.
* ESP32-S3-WROOM-1 at rot 0: antenna end toward +Y.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent

MAIN_OUTLINE = [(3, 10), (97, 10), (97, 110), (3, 110)]
COVER_OUTLINE = [(3, 6.5), (85, 6.5), (85, 100), (16, 100), (3, 87)]   # 13 mm 45° chamfer, hinge-side top

# Display: HS24CG003-ARX, 60.26 x 42.72 module in landscape, centred on the screen window (48, 78).
# Its 17.9 mm tail leaves the RIGHT short edge (+X) and folds 180 deg under the panel into J2.
TFT = {"center": (48, 78), "size": (60.26, 42.72), "fpc_exit": "+X"}
TFT_BOX = (48 - 30.13, 78 - 21.36, 48 + 30.13, 78 + 21.36)   # X 17.87..78.13, Y 56.64..99.36

MAIN = {
    # MCU block (under the TFT; needs the 3.5 mm spacer: module is 3.1 mm tall)
    "U1": (31, 76, 0), "C6": (19.0, 88.4, 0), "C7": (19.0, 86.6, 0), "R7": (15.0, 88.4, 0),
    "C8": (15.0, 86.6, 0), "R8": (41.5, 64, 90),   # C6/C7/R7/C8 above pin 1: the left pin column escapes west
    "SW10": (39.5, 57.5, 0), "J5": (52, 95, 0),   # debug pads moved off the ESP32 escape path
    # USB-C + VBUS
    "J1": (7.6, 92, 270), "R5": (12.5, 97.5, 90), "R6": (12.5, 86.5, 90),
    "D1": (16.0, 99.5, 0), "C5": (16.0, 102.0, 0),
    # Battery input + reverse-polarity FET
    "J6": (27, 45, 0), "Q1": (33, 47.5, 0), "R3": (33, 51.5, 0), "R4": (36.5, 51.5, 0),
    # Buck (TPS629210) under the TFT
    "C1": (46.5, 64.5, 90), "C2": (46.5, 59.5, 90), "U2": (51, 62, 0), "L1": (56.5, 62, 0),
    "C3": (61.5, 64.5, 90), "C4": (61.5, 59.5, 90), "R1": (51, 65.5, 0), "R2": (51, 58.5, 0),
    # Battery sense
    "R9": (44.5, 89.5, 90), "R10": (44.5, 86.3, 90), "C9": (47.0, 86.3, 90),
    # Display rail, connector, backlight
    "J2": (64.0, 69, 90), "Q2": (74.5, 84.5, 0), "R11": (77.5, 84.5, 90), "C10": (69.5, 86, 90),   # J2 under the panel: opening at X 69.8 faces +X
    "C11": (72, 86, 90), "R12": (68, 82, 90), "R29": (65.5, 82, 90), "Q7": (77, 80, 0), "R13": (80.5, 80, 90),   # Q2/Q7 clear of the folded tail (X 70-80, Y 60-78)
    # Hinge FFC connector (cable toward the hinge, +X)
    "J3": (92, 70, 270),
    # H-bridge + speaker pads (speaker body Ø15 at (74, 45) — keep clear)
    "Q5": (48, 47.5, 0), "Q3": (48, 43.5, 0), "Q6": (55, 47.5, 0), "Q4": (55, 43.5, 0),
    "R14": (44.5, 49.5, 90), "R15": (44.5, 42, 90), "R16": (58.5, 49.5, 90), "R17": (58.5, 42, 90),
    "C12": (51.5, 51, 0), "J7": (62.5, 47, 0),
    # Dome (white LEDs at the top edge, under the dome light guide at X = 20)
    "D2": (17, 108.3, 0), "D3": (23, 108.3, 0), "R18": (17, 106, 0), "R19": (23, 106, 0),
    "Q8": (28, 106.5, 0), "R20": (28, 103.6, 0),
    # Status R / Y / G (light guides up to Y 130)
    "D4": (42, 108.3, 0), "D5": (50, 108.3, 0), "D6": (58, 108.3, 0),
    "R21": (42, 106.1, 0), "R22": (50, 106.1, 0), "R23": (58, 106.1, 0),
    # Red dots above the screen
    "D7": (42, 104.3, 0), "D8": (54, 104.3, 0), "R24": (37, 104.3, 0), "R25": (63, 104.3, 0),
    # Green status window (48, 19) 30 x 12
    "D9": (42, 19, 0), "D10": (54, 19, 0), "R26": (42, 16.2, 0), "R27": (54, 16.2, 0),
    # Keys: switch centre = cap centre
    "SW1": (82, 29.5, 0), "SW2": (82, 14.5, 0), "SW3": (74.5, 22, 0), "SW4": (89.5, 22, 0),
    "SW5": (16, 26, 0), "SW6": (38, 36, 0), "SW7": (58, 36, 0), "SW8": (16, 50, 0),
    "SW9": (92, 100, 0), "R28": (87.5, 100, 90),
}
MAIN_HOLES = [  # NPTH (x, y, diameter): alignment pins + strain-relief holes
    (6, 13, 2.2, "align"), (95, 55, 2.2, "align"), (33, 108.5, 2.2, "align"),
    (27, 41.3, 3.0, "strain_relief_bat"), (62.5, 51, 2.5, "strain_relief_spk"),
]

COVER = {
    "J4": (7, 66, 90), "R1": (74, 19.5, 0), "D1": (74, 15, 0),
}
COVER_KEYS = {  # ref: (x, y)   labels follow design.COVER_KEYS order
    "SW1": (20, 63), "SW2": (33, 63), "SW3": (46, 63), "SW4": (59, 63), "SW5": (72, 63),
    "SW6": (20, 52), "SW7": (33, 52), "SW8": (46, 52), "SW9": (59, 52), "SW10": (72, 52),
    "SW11": (20, 37), "SW12": (33, 37), "SW13": (24, 15), "SW14": (52, 15),
}
COVER.update({k: (x, y, 0) for k, (x, y) in COVER_KEYS.items()})
COVER_HOLES = [(8, 12, 2.2, "align"), (80, 95, 2.2, "align"), (80, 30, 2.2, "align")]

MM2MIL = 1 / 0.0254


def board(name, outline, parts, holes, pcb_uuid):
    return {"name": name, "pcb": pcb_uuid,
            "outline": [[round(x * MM2MIL, 2), round(y * MM2MIL, 2)] for x, y in outline],
            "parts": {r: [round(x * MM2MIL, 2), round(y * MM2MIL, 2), rot] for r, (x, y, rot) in parts.items()},
            "holes": [[round(x * MM2MIL, 2), round(y * MM2MIL, 2), round(d * MM2MIL / 2, 2)] for x, y, d, _ in holes]}


if __name__ == "__main__":
    out = {"mainboard": board("mainboard", MAIN_OUTLINE, MAIN, MAIN_HOLES, "e33dcd1f4ea25f16"),
           "cover": board("cover", COVER_OUTLINE, COVER, COVER_HOLES, "5e5c8334ca7968d6")}
    (HERE / "layout.json").write_text(json.dumps(out, indent=1))
    import design
    for nm, src, pl in (("mainboard", design.MAIN, MAIN), ("cover", design.COVER, COVER)):
        refs = {p["ref"] for p in src}
        print(nm, "unplaced:", sorted(refs - set(pl)), "unknown:", sorted(set(pl) - refs))
