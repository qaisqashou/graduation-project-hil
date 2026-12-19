# Separate projects and bench archives

For the working bench, open the [serial dashboard](../hil-dashboard/src/) and [Mega sketch](../hil_firmware/hil_firmware.ino).

| Folder | Purpose |
|---|---|
| [Original simulator](prototypes/simulator-original/README.md) and [revised simulator](prototypes/simulator-revised/README.md) | Standalone React demos |
| `aurelia_emulator/` | Controller emulator for a second Arduino. See the [build guide](../docs/aurelia-emulator/07_firmware_build_and_test.md). |
| [LCA710 bench test](LCA710_Bench/LCA710_Bench.ino) | Standalone Mega sketch for testing the LCA710 with the Aurelia disconnected. |
| `local/phase1-bench-9f49905/` | Separate Git checkout with its own dashboard, firmware and diagnostics |
| `local/Group1_LCA710_Test/` and `local/mega_hil_firmware_2f03029/` | Earlier Mega sketch copies |
| `local/builds/` | Previous Mega build outputs |

Git ignores `local/`. Earlier Phase 1 records refer to these local copies under `tmp/`.
