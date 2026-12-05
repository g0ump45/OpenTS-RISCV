# OpenTS-RISCV

Private experimental RISC-V Linux port of the latest local OpenTS-A PortMaster source, targeting Batocera on StarFive JH7110 / VisionFive 2. No public release is authorized.

The 5 December experimental parity branch adds the latest local Android
multiplayer features (source f8ca22e, v1.4.2 plus game rules), language resources,
shared stability fixes and native equivalents for touch, setup and updates.
The approved December 4 source/package remains separate. SDL 256 and 1024x576
remain recommended. See TESTER.md for feature and saved-cutscene regression checks.

Native services use Batocera's existing Python 3, TLS and libarchive; no runtime
libraries or game data are bundled. Downloader manifests use Android's pinned
metadata. Public rooms/profiles use the same existing Android endpoints and are
contacted when requested. Setup/update actions require confirmation. Profile
keys remain under the user's save directory and are never packaged.

## Test builds before hardware

Double-click **Run Pre-Hardware Tests.cmd** on the prepared PC. It rebuilds the current source, runs the pre-hardware gate and writes a local HTML report at `.local/prehardware-latest/report.html`. See [PREHARDWARE.md](PREHARDWARE.md) for setup, coverage and limits. The latest shareable results are in [evidence/prehardware/report.json](evidence/prehardware/report.json); screenshots and game files remain local.

The lab uses the tester's exact Batocera v44 JH7110 image dated 22 November 2026. Non-graphical tests resolve the image's own libraries. Graphical cases use its SDL2 with a separately recorded software-GPU layer and headless Wayland display; they do not emulate the board's PowerVR driver. The pipeline never sends a build automatically. Packaging refuses a failed report, a different Game executable or source changes after testing.

The expanded regressions exposed and fixed Linux legacy-font mapping and mixed-case asset filename lookup in this isolated fork. Existing ARM64/Android projects were not edited. The initial ZIP and initial report remain historical baselines; use the checksum and run identity in the latest report to identify a tested build.

The source base is the 2026-11-29 menu/cutscene scaling revision under `F:\OpenTS-A Portmaster\display-test-20261128\latest`. `provenance/source-manifest.json` records the imported files and their SHA-256 hashes. The existing Android and ARM64 projects and build directories remain separate.

The port reuses the SDL2 controller mappings, analog cursor, keyboard/mouse handling, presentation and menu/cutscene scaling, miniaudio implementation and save code. Reuse is not evidence of working physical hardware or cross-port save compatibility. The engine save stamp is still 0.2.0.

## Build

Use Linux with CMake >=3.24, Ninja, Clang 18, LLD, the riscv64-linux-gnu GCC 13 cross-toolchain, pkg-config and QEMU user emulation. Supply a RISC-V sysroot containing libc development files, libstdc++ and SDL2 development files:

```sh
export OPENTS_RISCV_SYSROOT=/absolute/path/to/sysroot
bash scripts/build-riscv64.sh
bash scripts/test-qemu.sh
python3 scripts/package-tester.py
```

The initial development sysroot uses official Ubuntu 24.04 riscv64 packages. This is a cross-build and emulation baseline, not proof of compatibility with a particular Batocera image. A matching Batocera SDK and tester image/version are needed to validate the final runtime ABI. The target is RV64GC / LP64D; no vector extension is required.

See `TESTER.md` for installation and diagnostic logs. No game assets, saved games, credentials or existing binaries are imported. The source retains its GPL-3.0-or-later license and applicable additional terms; dependency notices are included.

Actual build and test results are recorded in `evidence/REPORT.md`. This first executable requires GLIBC 2.38 and GLIBCXX 3.4.31; compatibility with the tester's Batocera version remains pending.

For the prepared Ubuntu 24.04 WSL environment, `bash scripts/bootstrap-ubuntu24.sh` obtains official packages, then `bash scripts/run-wsl-build.sh` builds in a separate `/opt/opents-riscv-20261130` workspace and copies binaries and evidence back. The bootstrap installs host build tools; it does not modify the Android or ARM64 distributions.
