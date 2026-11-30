# OpenTS-RISCV development results — 30 November 2026

This is the initial-build baseline report. Later exact-image testing, fixes and results are documented in `PREHARDWARE.md`, `evidence/prehardware/report.json` and `evidence/PREHARDWARE-RESULTS.md`. Later fixes do not modify the original ARM64/Android projects; initial statements about unchanged implementation describe this baseline snapshot.

## Delivered

An isolated RISC-V source workspace and a private repository at https://github.com/g0ump45/OpenTS-RISCV. GitHub's repository settings explicitly reported “This repository is currently private” before the first source upload; the connected repository API independently returned `visibility: private`. No release, tag, Pages site, public repository or collaborator invitation was created.

The base is the latest local 2026-11-29 menu/cutscene scaling source at `F:\OpenTS-A Portmaster\display-test-20261128\latest`. All 1,293 imported-file hashes were checked against the original source. Original Android/ARM64 projects and build directories were not edited. Controls, scaling, audio, directory handling and save implementation match the imported source; the engine save/version stamp remains 0.2.0.

New work includes an RV64GC/LP64D Clang cross-toolchain, isolated Ubuntu sysroot bootstrap, native WSL build staging, a Batocera Ports launcher with separate saves/logs, QEMU test scripts, portable compression/audio checks and tester packaging. The crash reporter now reads the RISC-V PC and return-address registers and avoids applying the ARM64 stack-frame walk to RISC-V. Build identity uses the target system processor when Clang does not provide an architecture identifier.

## Actual results

| Check | Result |
|---|---|
| RISC-V Release engine and SDL probes | Built successfully with Clang 18.1.3, GCC 13 cross C++ library and Ubuntu 24.04 riscv64 sysroot |
| ELF inspection | ELF64 little-endian RISC-V, compressed instructions, double-float ABI, RV64GC; no vector extension required |
| QEMU 8.2.2 display checks | Passed resizing, aspect ratios, portrait/landscape, simulated HiDPI, input mapping and letterbox rejection |
| QEMU menu/movie presentation checks | Passed source-region bounds, offsets, scaling and restoration of the gameplay frame |
| QEMU portability checks | Passed 64-bit pointer check, aligned/unaligned LZO compression roundtrip and synthetic PCM WAV decoding through miniaudio |
| Full-engine QEMU skirmish | Grand Canyon with one AI, 120 presented frames, queued SDL quit, game loop finished, exit status 0 using Linux-local game data |
| Launcher checks | Passed architecture rejection, diagnostic-only mode, missing engine/data, paths containing spaces, exit propagation and preservation of an existing save sentinel |
| Source preservation | Passed original 1,293-file hash comparison; existing implementation files retained |

The first full-engine test used Windows-mounted game data. It rendered 120 frames and finished the game loop, but reached the 300-second timeout during shutdown (`QEMU_ENGINE_STATUS=124`) and logged an audio stream stop warning. The same executable passed with exit status 0 after using Linux-local core assets, with no code change. Both logs are retained. The smoke interposer is test-only and is excluded from the tester package.

Build warnings include inherited missing-override warnings. There are no remaining compiler/linker failures in this build. The source archive build stamp reports an unknown Git revision because native Linux staging uses a source snapshot; the executable SHA-256 and RISC-V source manifest identify the delivered build in `BUILD-INFO.txt`.

## Limitations and next tester evidence

The initial runtime is Ubuntu RISC-V, not a matching Batocera SDK. The executable requires GLIBC 2.38, GLIBCXX 3.4.31 and SDL2. The tester's Batocera version is not yet known; the user requested that the build remain experimental while they ask the tester. An older runtime may require a rebuild against that image's SDK. No system libc or display-driver replacement is packaged.

Not verified: VisionFive 2 GPU/display backend, physical controller/touch/zoom behavior, audio-device output and synchronization, suspend/resume, long sessions, loading an existing ARM64/Android save, campaign coverage or actual cutscene playback on RISC-V. Synthetic movie presentation checks do not establish movie playback compatibility. Compression roundtrips do not establish full saved-game compatibility. QEMU software rendering is not a board performance measurement.

The tester ZIP includes the RISC-V Game executable, launcher, installation instructions, build information, source fingerprint, licenses and diagnostic evidence. It contains no game assets, saved games, credentials, host runtime libraries or test interposers. The launcher writes settings/saves and timestamped logs beneath `/userdata/saves/opents-riscv`; it does not migrate or overwrite the other ports' save directories.

Return the startup log, Batocera version, display resolution, controller model and results for menus, cutscenes, a skirmish, audio and save/reload. The private repository is the development destination; no public release is authorized.
