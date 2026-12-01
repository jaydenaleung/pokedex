"""Compile the firmware with arduino-cli (second toolchain check next to `pio run`).

Assembles firmware/.arduino/pokedex/ (gitignored) from src/, include/ and lib/pokecore, then runs
arduino-cli against the ESP32 core 3.3.12 with the same libraries PlatformIO resolved
(.pio/libdeps/pokedex — run `pio run` once first so they exist).

Usage (from firmware/):  python tools/arduino_build.py
"""
import pathlib
import shutil
import subprocess
import sys

FW = pathlib.Path(__file__).resolve().parents[1]
SK = FW / ".arduino" / "pokedex"
CLI = shutil.which("arduino-cli") or r"C:\Program Files\Arduino CLI\arduino-cli.exe"
LIBDEPS = FW / ".pio" / "libdeps" / "pokedex"

if SK.exists():
    shutil.rmtree(SK)
(SK / "src").mkdir(parents=True)
for f in list((FW / "src").glob("*")) + list((FW / "include").glob("*")) + list((FW / "lib/pokecore/src").glob("*")):
    shutil.copy(f, SK / "src" / f.name)
shutil.copy(FW / "partitions_16mb.csv", SK / "partitions.csv")     # arduino-esp32 picks this up automatically
(SK / "pokedex.ino").write_text("// Sketch shell: the firmware lives in src/ (setup()/loop() in src/main.cpp).\n")

libs = [d for d in LIBDEPS.iterdir() if d.is_dir()] if LIBDEPS.exists() else []
if not libs:
    sys.exit("run `pio run -e pokedex` once first: arduino_build.py reuses its resolved libraries")
inc = f'-DLV_CONF_INCLUDE_SIMPLE -DLV_LVGL_H_INCLUDE_SIMPLE "-I{SK / "src"}"'
fqbn = ("esp32:esp32:esp32s3:FlashSize=16M,PartitionScheme=custom,CDCOnBoot=cdc,USBMode=hwcdc,"
        "PSRAM=disabled,CPUFreq=160")
cmd = [CLI, "compile", "--fqbn", fqbn, "--warnings", "default",
       "--build-property", f"compiler.cpp.extra_flags={inc}",
       "--build-property", f"compiler.c.extra_flags={inc}",
       "--build-property", f"compiler.S.extra_flags={inc}",
       "--build-path", str(FW / ".arduino" / "build")]
for d in libs:
    cmd += ["--library", str(d)]
cmd.append(str(SK))
print(" ".join(f'"{c}"' if " " in c else c for c in cmd))
sys.exit(subprocess.run(cmd).returncode)
