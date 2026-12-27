#!/usr/bin/env bash
# Rebuild and run the Aurelia emulator host replay (BC-1 r1.1 + BC-2 r1). Exits non-zero on any failure.
# Run from anywhere. Host compiler: GCC 7.4.0 bundled with Questa (already installed; nothing else is installed).
# The executable goes in tmp/aurelia-emulator-host (gitignored). Override with EMU_TEST_OUT; override the compiler directory with GXX_DIR.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GXX_DIR="${GXX_DIR:-/c/altera_lite/25.1std/questa_fse/gcc-7.4.0-mingw64vc16/bin}"
OUT_DIR="${EMU_TEST_OUT:-$HERE/../../../tmp/aurelia-emulator-host}"
export PATH="$GXX_DIR:$PATH"
mkdir -p "$OUT_DIR"
g++ -std=c++11 -Wall -Wextra -Werror -Wshadow -O1 \
    "$HERE/test_replay.cpp" "$HERE/../EmulatorController.cpp" \
    -o "$OUT_DIR/emu_replay.exe"
"$OUT_DIR/emu_replay.exe"
