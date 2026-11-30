"""Build and run the pokecore host tests with zig's bundled clang (pip install ziglang).

Usage: python tools/host_test.py      (from firmware/)
PlatformIO users with a host GCC can run `pio test -e native` instead.
"""
import pathlib
import subprocess
import sys
import tempfile

FW = pathlib.Path(__file__).resolve().parents[1]
exe = pathlib.Path(tempfile.gettempdir()) / ("pokecore_tests" + (".exe" if sys.platform == "win32" else ""))
cmd = [sys.executable, "-m", "ziglang", "c++", "-std=c++17", "-O1", "-Wall", "-Wextra",
       "-I", str(FW / "lib/pokecore/src"),
       str(FW / "lib/pokecore/src/pokecore.cpp"), str(FW / "test/test_core/test_core.cpp"),
       "-o", str(exe)]
print(" ".join(cmd[2:]))
subprocess.run(cmd, check=True)
sys.exit(subprocess.run([str(exe)]).returncode)
