# Handoff prompt: paste this into a local Claude Code session

> Paste everything below the line into Claude Code on your own computer, opened in a clone of `jaydenaleung/pokedex` with branch `claude/pokedex-handheld-hardware-38ebs1` checked out. The **Onshape** MCP is already added. Add **EasyEDA Pro** with `claude mcp add easyeda-pro -- easyeda-pro --mcp stdio`, keep the EasyEDA Pro desktop client open, and run `/mcp` to confirm both show as connected. No Bambu Lab MCP is needed: I slice the STL files myself.

---

You are my lead hardware, firmware and mechanical engineer. You are taking over a handheld Pokédex project from an earlier cloud session. That session finished the architecture (Stage 1) and the bill of materials (Stage 6) and pushed them to this branch. The Onshape MCP is connected, and EasyEDA Pro is reachable through its desktop-client CLI, which runs as an MCP server via `easyeda-pro --mcp stdio` (rules in section B0). There is **no Bambu Lab MCP**: for printing, you hand me STL files plus the slicer settings to use, and I slice and print them myself in Bambu Studio.

**Your job:** carry out Stages 2, 3, 4, 5 and 7 end-to-end, autonomously, and verify each stage yourself. Stop only at the human-verification gates listed in section D.

Work on branch `claude/pokedex-handheld-hardware-38ebs1`. Commit after each stage with a clear message and push.

## A. Read first (source of truth)

1. `PROJECT_SPEC.md` **rev C.1**: architecture, power, GPIO map, key matrix, hinge FFC pin-out, mechanical envelope, UI, firmware plan.
2. `BOM.md` **rev C.1**: parts with LCSC/JLC numbers, the JLC cost model and the coupon plan.
3. Connector guide (plan view + pin maps): https://claude.ai/artifact/SQtkwAv4Usaf3F7LvVDGkk. If you can't open it, everything in it is also in `PROJECT_SPEC.md` §3.

**Where the specs disagree with the original prompt (section F), the rev C.1 spec wins.** My later decisions are:

| Topic | Decision (supersedes the original prompt) |
|---|---|
| Camera / AI | No camera, no AI scan, no API calls. Remove them entirely |
| Wi-Fi / BLE | No Wi-Fi or BLE: radio never initialised, stacks disabled in `sdkconfig`. Updates go over USB-C only. No web sync |
| Looks | Must look **exactly like the anime Kanto Pokédex**, per the two reference images from the cloud session. See section C |
| Cover thickness | The cover (the side without batteries) is **thin**: ≈ 7.5 mm |
| Power switch | None. The lid acts as the power switch (lid switch → deep sleep ≈ 50 µA) |
| Assembly | **Minimal.** JLC does all SMD. I can hand-solder **easy THT only**; I cannot solder SMD. The only planned hand joints are 4 THT pads (battery-holder leads, speaker leads) |
| Budget | **≤ $100 all-in, including JLC PCB + PCBA + 35 % US duty + shipping + off-board parts**, using my coupons (section E). The current estimate is ≈ $86–92 |
| Storage / audio | No microSD. All content lives in the ESP32-S3's 16 MB flash; voice readouts are Codec2 2400 bit/s, rendered offline with Piper |
| MCU | ESP32-S3-WROOM-1-**N16** (no PSRAM; GPIO35–37 are free) |
| Power path | 4 × AA → AO3401A reverse-polarity FET (gate tied to VBUS for back-feed block) → **TLV62569** buck at 3.3 V (runs at 100 % duty down to the 3.6 V cut-off). No buck-boost, no 5 V rail |
| Keys | 22 keys in a direct 5 × 5 GPIO matrix. No TCA8418, no TCA9555 |
| Audio | 4-MOSFET H-bridge (2 × AO3400A + 2 × AO3401A) driven by ESP32 MCPWM with dead-time. No MAX98357A |
| LEDs | Discrete 0603 LEDs (all JLC Basic). No addressable LEDs |
| Hinge | 18-pin 0.5 mm Type A FFC wound as a clock-spring around a 6 mm stainless tube axle inside a Ø12 printed barrel. It uses the **same ZIF part (C11054)** as the display |
| Fasteners | No McMaster order. Snap-fit shells, no screws. AliExpress tube and magnets |
| Extended parts | **5 in total**: ESP32-S3-N16, TLV62569, USB-C, FPC ZIF (main), FPC ZIF (cover). Keep every other part a JLC **Basic** part, or **Preferred Extended** (no loading fee on Economic). Every Extended part costs $3.07 plus 35 % duty |
| Printing | No Bambu MCP and no `.3mf` projects. Deliver **STL files + `print/PRINT_SETTINGS.md`** (per-part settings for Bambu Studio on my **H2C**). I slice and print |
| PCBs | Both boards are 2-layer and **≤ 100 × 100 mm** (mainboard ≤ 94 × 100, cover ≤ 82 × 96). SMD on one side only, ordered as two Economic PCBA batches |

## B. Stage plan (run in order; self-verify each stage)

### B0. EasyEDA Pro CLI rules (apply to all of Stage 2)

Complete the design task through the EasyEDA Pro desktop client's command line (`easyeda-pro`), which you use through the MCP server `easyeda-pro --mcp stdio`:

1. **Strictly follow the steps in https://prodocs.easyeda.com/storage/texts/api/guide/cli-for-ai.md.** Fetch and read it before the first EasyEDA command, and follow its order of operations exactly. If it conflicts with anything in this prompt about *how* to drive EasyEDA, the guide wins.
2. **Before starting,** run `easyeda-pro doctor` to confirm the endpoint connection state. Then **confirm the project name and other details with me** (workspace/team, and whether to create new projects or open existing ones). This is gate D0: wait for my reply.
3. **After each key command,** check the response's `ok` field and the artifacts on disk, then report:
   - the project directory,
   - the paths of the exported artifacts,
   - the session shutdown result.

   If `ok` is false or an artifact is missing, stop, diagnose and retry before moving on. Never report success from the command alone.

Suggested project names (confirm at D0): `pokedex-mainboard` and `pokedex-cover`.


### B1. Onshape API budget (applies to all of Stage 3)

Onshape enforces an **annual** API-call quota on API-key calls. Per [Onshape's API limits page](https://onshape-public.github.io/docs/auth/limits), it is about **2,500 calls/year** on Free, EDU Student and Standard; 5,000 per user on Professional; and 10,000 on Enterprise. You may use the whole quota, but the project **must fit inside it**, because there is no top-up until the year resets. Treat every call as expensive:

1. **Confirm the budget at D0.** Ask me for my plan and how many calls I've already used this year (shown on my Onshape account page). Budget = remaining quota − a **10 % reserve** for post-test-print fixes.
2. **Write FeatureScript locally first.** Author all parametric features in `mechanical/featurescript/*.fs` in the repo. Review and lint them offline, and push each Feature Studio in **one** update. Do not iterate by trial-and-error against the API.
3. **One source of parameters.** Drive every part from a single variable table / configuration generated from `PCB_DIMENSIONS.json`. A dimension change should then be one update, not one call per feature.
4. **Batch reads and exports:**
   - Read part lists, mass properties and bounding boxes once per milestone, not after every edit.
   - Export all STLs from a Part Studio in as few translation requests as possible.
   - Download each translation once; never poll in tight loops (use spaced status checks).
5. **Few documents.** One Onshape document with one Part Studio per assembly region (main body, hinge, cover, small parts) and one Assembly for the interference check.
6. **Log every call.** Append each call to `mechanical/onshape_api_log.csv` (time, tool or endpoint, purpose, running total). Report the running total at each commit.
7. **Checkpoint at 50 % of the budget.** Report progress against the plan.
8. **Hard stop at 90 %.** That is gate D6: stop and ask before spending more.
9. **On HTTP 429 or any limit error:** back off and stop retrying; tell me. Never loop retries.
10. **If the remaining budget can't finish Stage 3,** stop and propose alternatives, e.g. finishing the geometry locally with CadQuery/build123d from the same FeatureScript parameters and exporting STEP/STL without the API.

### Stage 2: PCBs in EasyEDA Pro (via `easyeda-pro`, per B0)

1. **Mainboard schematic.** Follow PROJECT_SPEC §1–§4: ESP32-S3-N16, TLV62569 + 2.2 µH inductor, AO3401A reverse-polarity FET with VBUS-gated gate, SS14 VBUS diode, Q2 3V3_SW load switch, ST7789 ZIF J2, hinge ZIF J3, USB-C J1 (CC 5.1 k ×2), H-bridge, 2N7002 backlight/dome drivers, 10 tactile switches (8 keys + lid + BOOT), 9 LEDs, THT pads BAT± and SPK A/B with strain-relief holes, VBAT divider 1 M/470 k + 100 nF, 3 spare GPIO test pads.
2. **Cover schematic.** 14 tactile switches in matrix rows R0–R2 × cols C0–C4, yellow LED + resistor, ZIF J4. FFC pin-out per spec §3.2.
3. **Display panel.** Pick ONE specific 2.8″ IPS 240×320 ST7789V panel with an **18-pin 0.5 mm FPC** and a published datasheet/pin-out, then map its pins. Check the backlight: its forward voltage must be ≤ 3.1 V at 20 mA for 3.3 V drive. If no panel qualifies, add a Basic TPS61040 constant-current boost and document why.
4. **JLC part classes.** Check every part's class in JLC's parts library and swap to a Basic or Preferred Extended part wherever possible. Confirm in particular: the inductor, SS14/B5819W, and the USB-C and ZIF alternatives.
5. **Layout.** Route both boards: 2-layer, SMD on one side, keep-outs per spec §4, and footprint positions that match spec §5 coordinates.
6. **Verify.** Zero ERC/DRC errors and no unconnected pins. Run a netlist sanity script that checks every ESP32 GPIO against spec §3 and confirms no shorted power nets.
7. **Export:** Gerbers, BOM and CPL in JLC format into `hardware/`, plus `PCB_DIMENSIONS.json` (outlines, mounting/snap points, every switch/LED/ZIF/USB/THT-pad position, panel position, battery bay).
8. **Cost check.** Re-price with the JLC quote tool if reachable, otherwise from the parts library. Update `BOM.md` with confirmed numbers and keep the total ≤ $100 after coupons.

### Stage 3: Enclosure in Onshape (FeatureScript, driven by `PCB_DIMENSIONS.json`, within the B1 API budget)

1. **Parts:**
   - Main front plate and rear shell. The rear shell has a snap battery door for a 1 × 4 flat AA holder.
   - Ø12 hinge barrel knuckles with FFC slots and a clock-spring cavity around a 6 mm axle.
   - Thin cover: outer shell + inner plate.
   - Key caps.
   - Light guides: from the board edge to the dome, the R/Y/G lights, the red dots and the green window.
   - Lid-switch plunger, magnet pockets (6 × 2 mm N52), cantilever snap clips.
2. **Tolerance and checks.** Use 0.2 mm clearances. Run interference checks with the PCBs imported as bodies.
3. **Multi-colour split** for zero-paint printing:
   - Pokédex red shells.
   - Matte black: D-pad, round A, dark keys, screen surround.
   - Light grey bezel; white square keys; blue keypad.
   - Silver silk dome ring; translucent blue dome.
   - Translucent red / yellow / green lights; red and blue pills.
4. **Export** print-ready STLs (and STEP) to `mechanical/`.

### Stage 4: Print package for my Bambu Lab H2C (STL + settings; no MCP)

I slice in Bambu Studio myself, so you deliver files and instructions only.

1. **STLs.** Export print-ready STLs from Onshape into `print/stl/`, in mm and already in their **print orientation**: flat face down, support-free wherever the geometry allows. Use one STL per colour body, with consistent origins, so multi-part colour bodies drop into Bambu Studio and stay registered when I select them together and choose "load as one object with parts".
2. **Naming.** Name files `<part>__<colour>.stl`, e.g. `main_front_plate__red.stl` and `main_front_plate__black_inlay.stl`.
3. **Write `print/PRINT_SETTINGS.md`.** For **every** part, list:

   | Setting | Notes |
   |---|---|
   | Filament | Material and colour (e.g. PLA Matte Pokédex red, PLA Silk silver, PETG translucent blue, PLA Basic white/black/light grey/blue) |
   | H2C nozzle / extruder assignment | So colour swaps are minimal-purge on the toolchanger |
   | Nozzle size and layer height | — |
   | Walls, top/bottom layers, infill % and pattern | — |
   | Supports | Expect none; if any, give type, location and interface settings |
   | Brim | — |
   | Plate type and bed temperature | — |
   | Special notes | Ironing on visible faces, seam position away from visible edges, slow first layer for light guides, 100 % infill / 4 walls for snap clips and hinge knuckles, any "pause at layer" for embedding magnets |

   Also include:
   - A **plate-by-plate grouping** suggestion: which parts share a plate and colour set.
   - Estimated print time and grams per plate, from your own volume estimate.
   - A **test-print list** to run first: tolerance coupon for the 0.2 mm clearances, snap-clip coupon, hinge knuckle + 6 mm tube fit, ZIF/FFC slot fit, key-cap fit.
   - Post-processing notes (e.g. ream the axle bore with a 6 mm drill).
4. **Verify.** Every STL is manifold/watertight (check with a mesh tool such as `trimesh` or `admesh`), every one is listed in `PRINT_SETTINGS.md`, and none exceeds the H2C build volume. **Do not send anything to a printer.**

### Stage 5: Firmware (`firmware/`, PlatformIO + Arduino-ESP32 3.x / ESP-IDF 5.x)

1. **Build setup:** LVGL 9 + LovyanGFX ST7789 at 320×240. Wi-Fi and BT disabled; USB-CDC console.
2. **Drivers:**
   - 1 kHz matrix scan + debounce, with ext1 wake (columns ANY_LOW when the lid is open, LID ANY_HIGH when closed).
   - MCPWM H-bridge audio with 3-level modulation, Codec2 + IMA-ADPCM decoders.
   - LED effects synced to the audio RMS envelope.
   - VBAT monitor with the alkaline lookup table.
   - Rail control and deep sleep.
3. **UI** per spec §6: INDEX 2×2, ENTRY tabs INFO/STATS/MOVES/EVO, keypad jump overlay, T9 search, MENU, Registered toggle stored in NVS.
4. **`tools/build_flash.py`:** pulls PokeAPI data, converts sprites, transcodes cries, renders voices with Piper, encodes them with Codec2, and builds a LittleFS image. **Do not commit any fetched sprites, cries or text.** Add them to `.gitignore`.
5. **Verify:** `arduino-cli compile` (and `pio run`) with zero errors. Add host-side unit tests for the matrix decoder, battery curve and Codec2 framing where practical.

### Stage 7: `ASSEMBLY_MANUAL.md`

Write it for a beginner, with these sections:
- Bench bring-up and smoke test: battery input, reverse polarity, the 3.3 V rail on USB vs. batteries, sleep current.
- Flashing and per-peripheral test sketches.
- The connector steps from the connector guide (ZIF latches, hinge FFC clock-spring, the 4 THT joints).
- Snap-fit and magnet assembly.
- Calibration: volume, LED and backlight brightness for battery life.
- Troubleshooting table.

## C. Look and IP rules

- The look is the anime Kanto Pokédex.
- **Main body:** blue lens dome top-left, with three small red/yellow/green lights beside it in a top band that stays visible when closed. A diagonal shoulder runs down to a chunky cylindrical hinge spine. Below the band:
  - A light-grey rounded bezel around a black 4:3 screen, with two red dots above the screen, a speaker grille at its bottom-right and a small red button at its bottom-left.
  - Under the bezel: a black round button, red and blue thin pills, a green rectangle (backlit window) and a black D-pad.
- **Cover inner face:** black screen panel at the top (decorative), a 2 × 5 blue keypad, two white square keys, two dark rectangular keys at the bottom, and a yellow round light at the bottom-right.
- **IP:** no official logos or wordmarks on the shell. Sprites, cries and flavour text are fetched by my own build script for personal use and are never committed.

## D. Human-verification gates: stop, summarise, wait for my approval

| Gate | When | What to give me |
|---|---|---|
| **D0** | Before the first EasyEDA Pro design command | The `easyeda-pro doctor` result and the proposed project names and details, for me to confirm (rule B0.2). Also ask for my Onshape plan and the API calls already used this year (rule B1.1) |
| **D6** | Onshape API usage reaches 90 % of the agreed budget, or any limit/429 error | Calls used, what's left to build, and options |
| **D1** | Before placing or paying for any order (JLCPCB, AliExpress, Amazon), or applying coupons at checkout | The final cart, quote and coupon mapping |
| **D2** | After Stage 2 DRC/ERC passes | Renders of both boards and the BOM/CPL. I'll eyeball them before Stage 3 locks to `PCB_DIMENSIONS.json` |
| **D3** | When the print package is ready | The STL list + `PRINT_SETTINGS.md` summary + test-print order, so I can slice and print myself |
| **D4** | Before flashing real hardware or powering an assembled board | — |
| **D5** | Any change that pushes the all-in total over $100, adds an Extended part, adds SMD hand-soldering, or contradicts a decision in section A | Show the trade-off and wait |

You may make, edit and verify files, run builds, query the MCP tools and push to the branch without asking.

## E. My JLC coupons (from my account, 2026-11-30)

**Planned use:**
- SMT Membership **$10** (orders over $1, valid until 2026-12-27) → mainboard PCBA batch.
- PCBA Special Offer **$9** (orders over $1, valid until 2026-12-30) → cover PCBA batch.
- PCBA Special Offer **$6** (orders over $1, valid until 2026-12-30) → spare.

**Also available:**

| Category | Coupons |
|---|---|
| PCBA (over $100) | $30 off $100 (to 12/11); BF PCBA $15 (to 12/16); BF PCBA Parts $15 (to 12/16) |
| PCB | JLCONE $8 (over $10, to 12/26); BF 1–4L $2 (over $10); $30 off $50; BF PCB $15 for EasyEDA (over $50); JLCONE $20 (over $50); BF FPC $25 (over $50) |
| Stencil | BF Stencil $15 (over $30); BF Nano-coated stencil $13 (over $0.10) |
| PCB Layout | **BF Layout Special $100 (over $0.10, valid until 2026-12-11)**: a fallback if EasyEDA routing stalls. JLC's layout service could route from our schematic |
| CNC | JLCONE $20 (over $1); BF CNC Special $20 (over $1); BF $10 CNC shipping (over $1). Option: a CNC stainless hinge barrel |
| 3D printing | BF 3DP $10 shipping. Option: a JLC3DP clear resin dome lens |
| JLCMC (mechanical) | Various shipping coupons and 10 % off shafts |

PCBA must be ordered before **2026-12-27**.

## F. Original prompt (my first message, verbatim, for context; section A overrides it)

> Build out the instructions attached. Uploaded are also pictures of the website - just for inspiration. Keep BOM under $100 excluding PCB and 3D printing (use JLCPCB PCBA).
>
> You are my lead hardware, firmware, and mechanical engineer. Build a complete, real-life handheld Pokédex hardware project from scratch using our connected MCP tools (**EasyEDA Pro**, **Onshape**, and **Bambu Lab**) along with **Arduino / ESP32 C++** code.
>
> ### 1. Visual & Functional Design (Anime-Accurate Kanto Clamshell Pokédex)
> The physical device and its UI must faithfully replicate the **classic Kanto Pokédex from the Pokémon anime**, matching the visual style and data depth of my AI class web app (`registered-to-pokedex.web.app`):
> - **Exterior Shell & Hinge:** Iconic Pokédex red hinged clamshell design with a left spine hinge, chamfered top profile, and a recessed front cover panel with subtle relief lines and an LED indicator strip when closed.
> - **Top-Left Scanner Dome & Status LEDs:** Large recessed circular **glowing cyan/blue lens dome** with a metallic/silver trim ring at the top left, accompanied by three smaller **red, yellow, and green LEDs** beside it that flash in sync with voice synthesis and scanning.
> - **Main Display & Controls (Left Inner Body):**
>   - Black bezel framing the main color screen with two tiny red indicator dots above the screen and a speaker grille + red indicator button below it.
>   - Below the bezel: a large dark-gray/black **circular action/scan button**, two horizontal pill-shaped **red and blue buttons** (e.g., Voice Readout / Register Toggle), a green mini-screen/status window (secondary OLED or backlit status bar), and a classic **cross D-pad**.
> - **Fully Functional Right Flip Cover (Inner Face):**
>   - Every control on the inner right flip cover must be **100% functional** using a custom daughterboard PCB and flexible ribbon/silicone wire harness routed cleanly through the spine hinge:
>     - **10-Key Blue Numeric Keypad (`0–9`):** Type any Pokédex ID number directly to jump straight to that Pokémon.
>     - **Two White Square Buttons:** Functional Prev/Next page or Back/Confirm keys.
>     - **Yellow Indicator LED:** Functional status/notification LED.
>     - **Two Dark Mode/Info Keys (or mini OLED touch/tactile buttons):** Switch modes (e.g., Stats / Moves / Evolution / Camera Scan).
> - **Software & Data Depth (Match My Web App):**
>   *(Paste any extra JSON fields or specific features from `registered-to-pokedex.web.app` here—e.g., AI camera scanning/identification, TTS voice readout, Pokédex entry number, species, types, height/weight, base stats, evolution chain, abilities, move list, and "Registered / Caught" tracker).*
>
> ### 2. Hardware & Architecture Requirements (Alkaline Powered — No LiPo)
> - **Brain & Connectivity:** **ESP32-S3** (with Octal PSRAM and Wi-Fi/BLE) to drive a smooth anime-styled color UI, store high-res sprites/cries on a microSD card, and call an AI vision/voice API over Wi-Fi when scanning real-world objects/cards.
> - **Alkaline Battery Power System (Strict No-LiPo Requirement):**
>   - Power the device exclusively from **replaceable alkaline batteries** (e.g., **4x AA or 4x AAA** in an accessible rear battery compartment with a screwed/latched cover).
>   - Include reverse-polarity protection, a high-efficiency **buck-boost converter** (to maintain rock-solid 3.3V and 5V rails across the full alkaline discharge curve from 6.0V fresh down to ~3.6V depleted), a physical power slide switch, and a resistor-divider battery level monitor so the UI shows remaining alkaline battery life.
>   - Include a **USB-C data-only port** (isolated from the battery rails via Schottky diodes) strictly for firmware flashing and serial debugging—no battery charging circuit.
> - **Display & Camera:** High-contrast 3.5" or 4.0" IPS TFT color display (480x320 or 800x480), plus a rear-facing **OV2640 or OV5640 camera module** positioned cleanly on the back shell for real-life scanning.
> - **Audio & Lighting:** I2S Class-D amplifier (**MAX98357A**) + compact cavity speaker for Pokédex voice readout and Pokémon cries, plus addressable NeoPixel/WS2812B LEDs behind the cyan scanner dome and red/yellow/green/yellow status diffusers.
>
> ### 3. Step-by-Step Execution Plan (Execute in Stages & Verify Each)
>
> #### Stage 1: System Architecture (`PROJECT_SPEC.md`)
> Create `PROJECT_SPEC.md` in my workspace defining:
> - Full system block diagram, alkaline battery power budget (active vs. deep-sleep current), and exact ESP32-S3 GPIO pinout table (including a GPIO matrix or I2C expander like TCA8418/MCP23017 so all left-body and right-cover buttons work without running out of pins).
> - Anime-inspired LVGL UI wireframe and state machine matching my web app's screens and data fields.
>
> #### Stage 2: Electronics & PCB Design (EasyEDA Pro MCP)
> - Design **two custom PCBs** in **EasyEDA Pro**:
>   1. **Mainboard PCB (Left Body):** Houses ESP32-S3, buck-boost power supply, I2S audio amp, microSD slot, display/camera connectors, left-side tactile switches, and a compact FFC/JST hinge connector.
>   2. **Flip-Cover Daughterboard PCB (Right Cover):** Houses the 10-key matrix switches, two white square button switches, lower black mode switches, and yellow status LED, connected to the mainboard via a thin flexible ribbon cable or 30AWG silicone wires routed inside the barrel hinge.
> - Export and verify netlists for both boards to ensure zero unconnected pins or shorted power nets.
> - Export exact PCB outlines, mounting hole coordinates, and switch/LED/screen/battery/USB-C positions to `PCB_DIMENSIONS.json`.
>
> #### Stage 3: Anime-Accurate 3D Enclosure (Onshape MCP)
> - Using `PCB_DIMENSIONS.json`, generate parametric FeatureScript parts in **Onshape** for:
>   - **Left Main Body:** Front inner plate + rear shell with rear **4x AA (or 4x AAA) alkaline battery bay**, removable battery door with brass insert screw, camera bezel cutout, speaker grille, and USB-C/microSD access slots.
>   - **Right Hinged Clamshell Cover:** Outer red shell with anime relief lines + inner bezel plate with cutouts for all 10 keypad buttons, 2 white square keys, yellow LED lens, and lower mode buttons, plus an internal wire channel leading into a **hollow-core steel-pin barrel hinge** and magnetic latch.
>   - **Multi-Color Parts for Zero-Paint Assembly:** Pokédex Red shells, Matte Black bezels/D-pad/action buttons, Silver Silk scanner ring, Translucent Cyan dome diffuser, Red/Yellow/Green/Blue button caps and LED light pipes.
> - Include brass heat-set insert bosses and 0.2 mm mechanical tolerances. Export print-ready `.stl` files.
>
> #### Stage 4: Slicing & Print Prep for Bambu Lab H2C (Bambu Lab MCP)
> - Configure build plates and `.3mf` print profiles tailored specifically for my **Bambu Lab H2C** (taking advantage of its multi-nozzle/multi-material toolchanger for zero-purge multi-color parts like the red shell with black accents and translucent diffusers, plus support-free orientation).
>
> #### Stage 5: Firmware (`firmware/`)
> - Write modular Arduino/PlatformIO C++ code for the ESP32-S3 using **LVGL** to recreate the classic anime Pokédex UI (cyan/green screen styling, animated voice waveform, stat bars, sprites, and registration toggle) matching my web app.
> - Implement full keypad entry (typing `0`–`9` buffers a 3/4-digit Pokédex ID on screen and jumps to that entry), mode switching from the right-cover keys, and deep-sleep idle timeout to maximize alkaline battery life.
> - Synchronize the top cyan dome and red/yellow/green/yellow LEDs to pulse during TTS audio playback and camera scans.
> - Compile with `arduino-cli` to verify zero build errors.
>
> #### Stage 6: Master Bill of Materials (`BOM.md`)
> Generate a complete Bill of Materials table with part numbers, quantities, estimated unit prices, notes, and direct links across a practical mix of:
> - **JLCPCB / LCSC** (Mainboard + Flip-Cover PCBs, SMT assembly, buck-boost converter ICs, GPIO expander, SMD passives)
> - **McMaster-Carr** (stainless hinge pins/tubes, AA/AAA battery spring contacts, M2/M2.5 socket head screws, brass heat-set inserts, miniature neodymium magnets for the clamshell latch)
> - **Amazon** (ESP32-S3 module, 3.5"/4.0" IPS display, cavity speaker, alkaline AA/AAA batteries)
> - **AliExpress** (OV2640/OV5640 camera module, dome lens/acrylic diffuser, tactile switches, FFC/JST hinge ribbon cable, WS2812B mini LEDs)
>
> #### Stage 7: Step-by-Step Assembly & Testing Manual (`ASSEMBLY_MANUAL.md`)
> Write an illustrated, beginner-friendly engineering manual covering:
> 1. **Bench Bring-Up & Smoke Test:** Verifying alkaline battery input, reverse-polarity protection, and 3.3V/5V buck-boost rails before connecting the ESP32-S3 or screen.
> 2. **Firmware Flashing & Peripheral Validation:** Step-by-step test sketches for the IPS screen, left controls, right-cover 10-key keypad, dome & status LEDs, camera, microSD card, and I2S audio.
> 3. **Mechanical & Hollow-Hinge Assembly:** Installing brass heat-set inserts and battery contacts, threading the ribbon/silicone wires cleanly through the barrel hinge without pinching, assembling the magnetic latch, and closing both shells.
> 4. **Final Calibration & Troubleshooting Guide:** Tuning audio volume, LED brightness (for battery efficiency), camera focus, and verifying every feature end-to-end.
>
> Start with **Stage 1 (`PROJECT_SPEC.md`)** and **Stage 6 (`BOM.md`)** first so I can review the pinout, battery layout, dimensions, and parts list before you begin laying out the PCBs in EasyEDA Pro.

## G. History of decisions (so you don't re-ask)

| Rev | Changes |
|---|---|
| A | Original architecture (ESP32-S3 N16R8, camera, TCA9555/TCA8418, MAX98357A, WS2812, 3.5″ display, McMaster hardware) |
| B | Camera and API removed; power switch removed; cover made thin and passive; 2.8″ 4:3 display; discrete LEDs; JLC-soldered battery holder and speaker; anime proportions traced from the reference images |
| C | Wi-Fi removed; JLC PCBA, duty and shipping moved inside the $100; Extended parts cut to 6 (no TCA8418, DRV5032, MAX98357A, microSD, JST-SH); FFC hinge; AliExpress replaces McMaster |
| C.1 | My coupons applied; battery and speaker moved to 4 hand-soldered THT pads; 5 Extended parts |

**Price research caveat:** prices are search snapshots from 2026-11-30, not live quotes. Re-check in the JLC tools before gate D1.

Begin by reading `PROJECT_SPEC.md` and `BOM.md`. Then confirm with `/mcp` that EasyEDA Pro and Onshape respond, read the EasyEDA CLI guide (B0.1), run `easyeda-pro doctor`, and stop at gate D0 to confirm the project details with me before starting Stage 2.
