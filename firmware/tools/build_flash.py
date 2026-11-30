"""Build the Pokédex content image (LittleFS) on your PC — for personal use only.

Pulls data from PokeAPI, converts sprites, transcodes cries, renders voice readouts with Piper
(offline TTS) and encodes them with Codec2 at 2400 bit/s, then writes firmware/data/ and builds /
uploads the LittleFS image with PlatformIO.

NOTHING this script downloads or generates is committed: firmware/data/ and firmware/.cache/
are in .gitignore (sprites, cries and flavour text are © their owners).

Requirements (all free / offline after the first download):
  pip install pillow
  ffmpeg            on PATH  (cry transcoding, resampling)
  piper             on PATH  + a voice model, e.g. en_US-ryan-medium.onnx  (https://github.com/rhasspy/piper)
  c2enc             on PATH  (from codec2: https://github.com/drowe67/codec2, `c2enc 2400 in.raw out.bit`)

Usage (from firmware/):
  python tools/build_flash.py --max 151                 # Kanto only, quick test
  python tools/build_flash.py --max 1025 --voice en_US-ryan-medium.onnx
  python tools/build_flash.py --upload                  # also flash the LittleFS image over USB-C
Flags: --no-voice / --no-cries skip those steps (the UI falls back gracefully).
"""
import argparse
import io
import json
import pathlib
import shutil
import struct
import subprocess
import sys
import time
import urllib.request

FW = pathlib.Path(__file__).resolve().parents[1]
CACHE = FW / ".cache" / "pokeapi"
DATA = FW / "data"
API = "https://pokeapi.co/api/v2"
TYPES = ["normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison", "ground", "flying",
         "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy"]
UA = {"User-Agent": "pokedex-handheld-build/1.0 (personal project)"}


# ----------------------------------------------------------------------------- fetch with cache
def get(url, binary=False):
    key = url.replace("https://", "").replace("/", "_").replace("?", "_")
    path = CACHE / key
    if path.exists():
        data = path.read_bytes()
    else:
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                    data = r.read()
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        time.sleep(0.05)   # be polite to PokeAPI
    return data if binary else json.loads(data)


def english(entries, field):
    for e in entries:
        if e["language"]["name"] == "en":
            return e[field]
    return ""


def clean(s):
    return " ".join(s.replace("\f", " ").replace("\n", " ").replace("­", "").split())


# ----------------------------------------------------------------------------- IMA-ADPCM (same as pokecore)
STEP = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88,
        97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658,
        724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660,
        4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818,
        18500, 20350, 22385, 24623, 27086, 29794, 32767]
IDX = [-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8]


def adpcm_encode(samples):
    pred, index, out, nib_prev = 0, 0, bytearray(), None
    for s in samples:
        step = STEP[index]
        diff = s - pred
        nib = 0
        if diff < 0:
            nib, diff = 8, -diff
        if diff >= step: nib |= 4; diff -= step
        if diff >= step >> 1: nib |= 2; diff -= step >> 1
        if diff >= step >> 2: nib |= 1
        d = step >> 3
        if nib & 4: d += step
        if nib & 2: d += step >> 1
        if nib & 1: d += step >> 2
        pred = max(-32768, min(32767, pred - d if nib & 8 else pred + d))
        index = max(0, min(88, index + IDX[nib]))
        if nib_prev is None:
            nib_prev = nib
        else:
            out.append(nib_prev | (nib << 4))
            nib_prev = None
    if nib_prev is not None:
        out.append(nib_prev)
    return bytes(out)


def to_pcm(src_bytes, rate, src_suffix):
    """Any audio -> mono s16le at `rate` via ffmpeg."""
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", src_suffix, "-i", "pipe:0", "-ac", "1", "-ar", str(rate),
                        "-af", "loudnorm=I=-18:TP=-2", "-f", "s16le", "pipe:1"], input=src_bytes, capture_output=True,
                       check=True)
    return struct.unpack("<%dh" % (len(r.stdout) // 2), r.stdout)


# ----------------------------------------------------------------------------- main build
def build(args):
    from PIL import Image  # noqa: WPS433 (optional dependency, only needed here)

    if DATA.exists():
        shutil.rmtree(DATA)
    for d in ("dex", "spr", "cry", "voice"):
        (DATA / d).mkdir(parents=True, exist_ok=True)
    records, detail = [], bytearray()
    have_ffmpeg = shutil.which("ffmpeg") is not None
    have_voice = (not args.no_voice) and shutil.which("piper") and shutil.which("c2enc") and args.voice
    if not have_ffmpeg:
        print("ffmpeg not found: skipping cries and voices")
    for pid in range(1, args.max + 1):
        sp = get(f"{API}/pokemon-species/{pid}")
        pk = get(f"{API}/pokemon/{pid}")
        name = english(sp["names"], "name") or sp["name"].title()
        genus = english(sp["genera"], "genus")
        flavor = ""
        for e in reversed(sp["flavor_text_entries"]):   # newest English entry
            if e["language"]["name"] == "en":
                flavor = clean(e["flavor_text"])
                break
        types = [TYPES.index(t["type"]["name"]) for t in sorted(pk["types"], key=lambda t: t["slot"])]
        stats = {s["stat"]["name"]: s["base_stat"] for s in pk["stats"]}
        st = [stats["hp"], stats["attack"], stats["defense"], stats["special-attack"], stats["special-defense"],
              stats["speed"]]
        abilities = ", ".join(a["ability"]["name"].replace("-", " ").title() for a in pk["abilities"])
        # evolution chain text
        chain = get(sp["evolution_chain"]["url"])["chain"]
        evo_names, evo_ids = [], []

        def walk(node, depth=0):
            sid = int(node["species"]["url"].rstrip("/").split("/")[-1])
            lvl = ""
            if node["evolution_details"]:
                d = node["evolution_details"][0]
                lvl = f" (Lv {d['min_level']})" if d.get("min_level") else f" ({d['trigger']['name']})"
            evo_names.append(("  " * depth) + node["species"]["name"].title() + lvl)
            evo_ids.append(str(sid))
            for nxt in node["evolves_to"]:
                walk(nxt, depth + 1)

        walk(chain)
        # level-up moves (latest version group that has data)
        moves = []
        for m in pk["moves"]:
            for v in m["version_group_details"]:
                if v["move_learn_method"]["name"] == "level-up":
                    moves.append((v["level_learned_at"], m["move"]["name"].replace("-", " ").title()))
                    break
        moves = sorted(set(moves))[:40]
        move_txt = "\n".join(f"Lv{lv:>3}  {mv}" for lv, mv in moves)
        blob = b"\0".join(s.encode("utf-8") for s in (flavor, abilities, "\n".join(evo_names), ",".join(evo_ids),
                                                        move_txt)) + b"\0"
        off = len(detail)
        detail += blob
        rec = struct.pack("<H16sBBHH6BHI28s", pid, name.encode("utf-8")[:15], types[0],
                          types[1] if len(types) > 1 else 0xFF, pk["height"], pk["weight"], *[min(255, x) for x in st],
                          len(blob), off, genus.encode("utf-8")[:27])
        assert len(rec) == 64
        records.append(rec)
        # sprite: 96 x 96 palette PNG
        url = pk["sprites"]["front_default"]
        if url:
            im = Image.open(io.BytesIO(get(url, binary=True))).convert("RGBA").resize((96, 96))
            im.quantize(colors=63, method=Image.Quantize.FASTOCTREE).save(DATA / "spr" / f"{pid:04d}.png", optimize=True)
        # cry: IMA-ADPCM 8 kHz, <= 1.5 s
        if have_ffmpeg and not args.no_cries and pk.get("cries", {}).get("latest"):
            pcm = to_pcm(get(pk["cries"]["latest"], binary=True), 8000, "ogg")[:12000]
            (DATA / "cry" / f"{pid:04d}.adp").write_bytes(b"ADP1" + struct.pack("<HHI", 8000, 0, len(pcm)) +
                                                          adpcm_encode(pcm))
        # voice readout: Piper -> 8 kHz -> Codec2 2400
        if have_voice:
            text = f"{name}. The {genus}. {flavor}"
            wav = subprocess.run(["piper", "--model", args.voice, "--output_file", "-"], input=text.encode(),
                                 capture_output=True, check=True).stdout
            pcm = to_pcm(wav, 8000, "wav")
            raw = struct.pack("<%dh" % len(pcm), *pcm)
            bits = subprocess.run(["c2enc", "2400", "-", "-"], input=raw, capture_output=True, check=True).stdout
            frames = len(bits) // 6
            (DATA / "voice" / f"{pid:04d}.c2").write_bytes(b"C2V1" + struct.pack("<BBH", 0, 0, frames) + bits[:frames * 6])
        print(f"\r{pid:4d}/{args.max} {name:<14}", end="", flush=True)
    (DATA / "dex" / "index.bin").write_bytes(b"DEX1" + struct.pack("<HH", len(records), 0) + b"".join(records))
    (DATA / "dex" / "detail.bin").write_bytes(bytes(detail))
    size = sum(f.stat().st_size for f in DATA.rglob("*") if f.is_file())
    print(f"\ncontent: {len(records)} entries, {size / 1e6:.2f} MB (LittleFS partition 13.9 MB)")
    if size > 13.5e6:
        sys.exit("content too large for the 13.9 MB LittleFS partition: lower --max or drop voices")
    target = "uploadfs" if args.upload else "buildfs"
    subprocess.run([sys.executable, "-m", "platformio", "run", "-e", "pokedex", "-t", target], cwd=FW, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--max", type=int, default=151, help="highest National Dex number to include (1..1025)")
    ap.add_argument("--voice", help="Piper voice model (.onnx) for readouts")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--no-cries", action="store_true")
    ap.add_argument("--upload", action="store_true", help="flash the LittleFS image over USB-C after building")
    build(ap.parse_args())
