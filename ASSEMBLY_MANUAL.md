# Pokédex handheld — Assembly & test manual (rev C.2)

Written for a first build. Work top to bottom; every step says what you should see before you go on.
Reference designators (J1, R12, …) match the silkscreen and `hardware/netlist/design.py`.

> **Safety / gate D4.** Nothing in this manual should be powered until you have read §1 completely.
> Use a current-limited bench supply (or a 4 × AA pack with a 200 mA fuse) for the first power-up.

---

## 0. What you need

| Item | Notes |
|---|---|
| Mainboard + cover board | From JLCPCB, all SMD parts already fitted |
| 2.4″ IPS panel HS24CG003-ARX (LCSC C5329583) | 16-pin 1.0 mm FPC, 17.9 mm tail |
| 16-pin 0.5 mm FFC, Type A (same-side contacts), 150 mm | Hinge cable |
| 1 × 4 AA holder with wire leads, 8 Ω ≤ 15 mm speaker with leads | |
| 6 mm OD stainless tube, cut to 104 mm | Hinge axle (file the ends smooth) |
| 4 × N52 magnets 6 × 2 mm | Lid latch |
| Printed parts | `print/PRINT_SETTINGS.md` (print the test coupons first) |
| Tools | Soldering iron (fine conical tip), solder, multimeter with a µA range, USB-C data cable, tweezers, 5.9 mm and 6.4 mm drills (hand-turned), CA glue, needle file |

You solder **only four through-hole joints** (battery and speaker leads). Everything else plugs in or snaps.

## 1. Bench bring-up and smoke test (mainboard alone)

Do this **before** connecting the display, the hinge cable or the cover.

### 1.1 Find the test points

| Net | Where to probe |
|---|---|
| Battery input `VBAT_RAW` | J6 pad 1 (square pad, marked BAT+) |
| `GND` | J6 pad 2, or J5 pin 1 |
| `VIN_SYS` (after the reverse-polarity FET) | C1 / C2 (22 µF, next to the buck) — the pad that is not GND |
| `3V3` | J5 pin 2 (debug pads), or C3 / C4 |
| `3V3_SW` (display rail) | C10 (10 µF next to the display connector J2) |
| UART debug | J5 pin 3 = TX (GPIO43), pin 4 = RX (GPIO44), 115200 baud (optional — USB is the normal console). Pin 5 = GPIO0 (BOOT), pin 6 = spare GPIO15 |

### 1.2 Resistance check (unpowered)

Meter on Ω: `3V3`→GND should read **> 1 kΩ** (it rises as the caps charge); `VIN_SYS`→GND **> 100 kΩ**.
A reading near 0 Ω means a solder bridge — inspect before powering.

### 1.3 Reverse-polarity check

Bench supply at **5.0 V, 50 mA limit**, connected **backwards** to J6 (+ to pad 2, − to pad 1).
Expected: current ≈ 0 mA, `3V3` = 0 V. The AO3401A (Q1) blocks reverse current. Disconnect.

### 1.4 Battery-input check

Supply **forwards**, 6.0 V (fresh 4 × AA), 100 mA limit:

| Measure | Expected |
|---|---|
| `VIN_SYS` | 5.95–6.0 V (Q1 is fully on) |
| `3V3` | **3.30–3.36 V** |
| `3V3_SW` | 0 V (firmware not running yet, gate pulled up = display rail off) |
| Supply current | < 20 mA (blank ESP32 may sit in the bootloader) |

Lower the supply slowly to **3.6 V**: `3V3` must stay ≥ 3.25 V down to about 3.5 V input
(TPS629210 runs at 100 % duty). That is the battery cut-off the firmware uses.

### 1.5 USB-only check

Remove the supply, plug USB-C into a PC: `VIN_SYS` ≈ **4.6 V** (VBUS minus the SS14 drop), `3V3` = 3.30 V.
With USB **and** the bench supply at 4.0 V connected, the bench supply current must not go negative
(Q1's gate is tied to VBUS through R3/R4, so USB never back-feeds the cells).

### 1.6 Sleep current (after flashing, §2)

Close the lid switch (press SW9 or the plunger), meter in series with the battery in µA range:
expected **≈ 25–60 µA** (buck 4 µA + ESP32 deep sleep + divider 4.4 µA + lid pull-up 3.3 µA + diode leakage).
More than 0.5 mA means the firmware did not reach deep sleep — check the serial log.

## 2. Flashing and per-peripheral tests

1. Install PlatformIO (`pip install platformio`). From `firmware/`:
   ```
   python -m platformio run -e pokedex -t upload
   ```
   If the port is not found: hold **BOOT** (SW10, inside the shell, just below the ESP32 module; or short J5 pin 5 to pin 1), plug USB, release BOOT, retry.
2. Open the console: `python -m platformio device monitor`. You should see
   `Pokedex up: wake=power-on battery=5.98 V (100%) entries=0`.
3. With no content image the device boots into **test mode** (`NO CONTENT IMAGE` screen):

| Peripheral | Test | Pass |
|---|---|---|
| LEDs | Power on / open the lid | Boot sweep dome → R → Y → G → dots, then the dome breathes; green window lit; cover yellow light lit once the hinge FFC is connected |
| Display + backlight | Screen shows the test-mode text | Text sharp, no tearing; MENU ▸ Brightness changes it (after content is loaded) |
| Every key (22) | Press each key | Each key beeps at its **own pitch** (pitch rises with key index: 1…0, BACK, OK, MODE, SEARCH, ▲▼◀▶, A, VOICE, REG, MENU) |
| Audio H-bridge | Key beeps | Clear tone; no click at rest (3-level PWM keeps the speaker at 0 V when idle) |
| Lid switch | Press the plunger (or close the lid) | Screen off within 30 ms, sleep current per §1.6; opening the lid wakes it |
| Battery monitor | Console line, or MENU ▸ Battery | Within ±0.1 V of your meter on `VIN_SYS` |
| Cover keypad | Keys 0–9, BACK, OK, MODE, SEARCH | Beep (proves the hinge FFC and its pin-mirroring) |

4. Load the content (your PC, personal use, never committed):
   ```
   pip install pillow           # plus ffmpeg, piper and c2enc on PATH (see the script header)
   python tools/build_flash.py --max 151 --voice en_US-ryan-medium.onnx --upload
   ```
   Re-boot: the INDEX screen appears. VOICE plays the readout and the dome/R/Y/G lights follow the voice.

## 3. Connectors

### 3.1 ZIF connectors (J3 hinge, J4 cover)

These are **flip-lock** (back-flip) connectors: lift the dark lid at the *back* of the connector by
about 90° with a fingernail, slide the cable in from the **front** (the side with the solder legs) until it
bottoms out (≈ 3.5 mm), then press the lid down until it clicks. They are **double-sided contact**, so
the cable's contact side may face up or down — but the **pin order** must be right (see below).
Never pull a cable with the lid closed.

### 3.2 Display FPC → J2

J2 is a 1.0 mm **non-latching, double-sided-contact** connector (no lid): the tail is held by friction.
The panel sits face-up behind the bezel window; its 17.9 mm tail leaves the panel's right-hand short edge
(toward the hinge), folds **180° under** the panel and pushes into J2's opening, which faces that edge.
Push it in straight until it bottoms out (≈ 2.5 mm of gold showing at most). Either face of the tail may
face up. The order is fixed by the fold: panel pin 16 (backlight anode) lands on J2 pin 1 (the end toward
the board's bottom edge). Do not twist the tail.

### 3.3 Hinge FFC clock-spring (J3 → J4)

1. Ream the knuckles (5.9 mm drill through K1, 6.4 mm through K2/K3/K4).
2. Plug one end of the 150 mm FFC into **J3** on the mainboard (contacts either way up).
3. Feed the free end through the **narrow entry slot** of knuckle K3 (the slot facing the mainboard).
4. With the axle tube pushed in through K1/K2/K3, wrap the cable **1¼ turns** around the tube inside K3's
   cavity (bend radius ≥ 4 mm — never crease it), then lead it out through K3's wide **window** toward the cover.
5. Feed it into the cover through the slot in the cover's hinge edge and plug it into **J4**.
6. Open and close the lid slowly 10 times: the coil must tighten/loosen without the cable rubbing an edge.
   The cover pin order is mirrored on purpose (cover pin k = main pin 17 − k) — a straight Type-A FFC is correct.

### 3.4 The four solder joints

| Pads | Wire | Notes |
|---|---|---|
| J6 pad 1 (square, BAT+) / pad 2 (BAT−) | AA holder red / black | Pass each lead **up through the Ø3 strain-relief hole** first, then into its pad from the top; solder underneath |
| J7 pad 1 / pad 2 (SPK A / B) | Speaker leads (either way round) | Lead the wires through the Ø2.5 relief hole next to J7 |

Tin the wire, insert, heat pad and wire together for 2 s, feed solder until it wicks through, remove the iron.
A good joint is a small shiny cone. Trim the excess lead to 1 mm.

## 4. Mechanical assembly (snap-fit, no screws)

1. Press the four magnets into their pockets (two in the main front shell, two in the cover inner plate) —
   check that each cover magnet **attracts** its main-body partner before gluing (drop of CA).
2. Main front shell, face down on a cloth: drop in the light guides (R/Y/G bars, red-dot pins, dome guide,
   green window), the dome lens and the buttons (A, pills, MENU, D-pad), and the lid plunger.
3. Lay the TFT into its pocket (glass toward the window), FPC on the hinge side.
4. Place the mainboard on the three locating pins (component side down toward the front shell); connect the
   display FPC (§3.2) and the hinge FFC to J3.
5. Place the speaker in its ring and the AA holder in the rear shell bay; solder §3.4 if not done yet.
6. Slide the hinge bracket's three tabs into the slots in the front shell's right wall.
7. Press the rear shell onto the front shell until all four clips click (left, right, bottom, top).
8. Cover: key caps into the inner plate (face down), cover board onto its pins, connect J4, snap the outer
   shell on (3 clips). Fit the cover knuckle web into its socket, push the axle through all knuckles.
9. Insert 4 × AA, close the battery door (tongue first, then press until the latch clicks).

## 5. Calibration

| What | How | Trade-off |
|---|---|---|
| Volume | MENU ▸ Volume (0–100 %, steps of 10) | Audio draws ≈ 90 mA average at 70 % |
| Backlight | MENU ▸ Brightness (10–100 %) | ≈ 0.6 mA per % — 40 % roughly doubles battery life vs 100 % |
| LED level | MENU ▸ LED level | Dome + lights ≈ 10–20 mA at 60 % |
| Sleep timeout | MENU ▸ Sleep after (30–300 s) | Shorter = longer battery life |
| Backlight current (hardware) | R12 + R29 (2 × 22 Ω, 1206) from the battery rail; the firmware scales the PWM with battery voltage (`BL_FULL_MA` = 70 mA in `src/display.cpp`) | 80 mA total is the panel maximum (20 mA per LED); lower `BL_FULL_MA` for battery life |

Expected runtime with alkaline AA at 50 % backlight, 60 % LEDs: **≈ 24 h** of mixed use; standby ≈ 4–5 years.

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Nothing at all, 0 mA | Cells reversed / dead, or lid closed | Check cell orientation; open the lid (lid closed = deep sleep) |
| `3V3` = 0 V with good battery | Q1 not conducting, or buck not starting | Check `VIN_SYS`; check U2 soldering (JLC photos), R1/R2 |
| Not detected on USB | Charge-only cable; or bootloader needed | Use a data cable; hold BOOT while plugging in |
| Backlight on, screen black | Display tail not fully seated in J2 | §3.2: push the tail fully home |
| Screen garbled / wrong colours | SPI too fast for the FPC | Lower `freq_write` in `src/display.cpp` to 26 MHz |
| Some cover keys dead | Hinge FFC not fully seated, or creased | Reseat J3/J4; replace the FFC if creased |
| Two keys trigger together | Ghosting when 3+ keys pressed | Expected (diode-free matrix); release and press one key at a time |
| Wakes immediately after closing the lid | Lid plunger does not reach SW9 | Shim the plunger flange; check the cover nub |
| Sleep current > 0.5 mA | Firmware not reaching deep sleep | Watch the console; check the lid switch reads LOW when closed |
| Crackle at high volume, resets | Weak cells sagging below 3.6 V | Fresh cells; lower the volume |
| "REPLACE BATTERIES" | Pack < 3.6 V for 5 s | Replace all four cells |
| No sound | Speaker leads / J7 joints | Reflow J7; speaker 8 Ω across J7 |
