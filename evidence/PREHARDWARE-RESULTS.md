# Pre-hardware lab results — 30 November 2026

Run: `20261130T030543Z-39f664e8fea3`. Automated gate: **PASS**. **31 checks passed; one optional capability is explicitly UNSUPPORTED.** All required checks passed.

The Windows entry point is `Run Pre-Hardware Tests.cmd`. It prevents overlapping Windows launches, rebuilds current source, runs the suite and opens the local HTML report after success. Logs and local captures are under `.local/prehardware-latest`. The reproducible procedure and limits are in `PREHARDWARE.md`.

## Exact input and execution scope

- Image: `batocera-jh7110-44-20261122.img.gz`, downloaded from the directory supplied by the user.
- Compressed bytes: 2234062775; SHA-256 `80a1948757332839a5559014851d131a222dff995a02f5701d07b09565484d00`.
- The supplied directory has no publisher checksum. HTTPS, exact byte ranges/ETag, gzip validation and a local SHA-256 pin the retrieved image; no independent publisher checksum is claimed.
- Target runtime observed in the image: Batocera 44 dated 22 November 2026, glibc 2.43, SDL 2.32.10. Bare-image loader resolution passed for Game and its C/C++/SDL dependencies.
- QEMU: qemu-riscv64 version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.16); CPU model `sifive-u54`; host kernel `6.18.58.1-microsoft-standard-WSL2`.
- Tested Game SHA-256: `39f664e8fea3313b0018407fbe0d3592584f3ad606363f8a5aa5ef24d860179a`.
- Matching source fingerprint on Windows and Linux: `fcebddedc8ab096efb78ded8b00c7d9fa7e5d6149ac6c8e55a4c473dda5850d8`.

This is extracted Batocera userspace in a chroot, not a booted VisionFive 2 kernel/board. Guests run as nobody. The image was read as a file; no physical disks or firmware were modified. Core runtime/library checks use the original image libraries.

The image only provides Wayland/KMSDRM and a PowerVR GPU stack. Graphical tests therefore use the image's actual SDL2 with an explicit lab-only Ubuntu Mesa softpipe overlay and a headless Weston display. Original Batocera system graphics files are not overwritten. Every added library is fingerprinted in `provenance/batocera44-software-graphics.json`. These software-GPU results do **not** prove the physical PowerVR/KMS/HDMI path. The overlay and emulator are excluded from tester packages.

## What passed

- Original-image library resolution, image version/libc and compiled SDL capability checks.
- Display resizing/aspect ratios, portrait/landscape, simulated HiDPI, input coordinate and letterbox assertions; menu/movie source regions and full-frame restoration.
- Real save-container roundtrips/corruption refusal and autosave contracts; LCW/LZO blocks, movie-delta golden output, UTF-8/font mapping and priority queue contracts.
- Audio decode, cache, ring, handle, level, mixer, stream and event-pool tests using synthetic inputs/null-device rendering.
- Required synthetic controller button/axis event delivery.
- Actual launcher and skirmish at 800x480, 1280x720 and 1920x1080 logical resolutions: 60 frames per case, main game loop finished and exit status 0. Full-game rendering uses a 640x360 lab window for emulation speed.
- Live F5 quick-save/F9 quick-load through private test hotkeys, valid OTSV save (1019650 bytes), `LOADING GAME [QUICKSAVE_SKIRMISH.SAV] - Complete`, resumed gameplay and clean exit. Generated save SHA-256 `a15143667072ab4ab7facf65300b3ec621d1e4111fe17c24afbc1323a2e1519d`; the save itself is not uploaded.
- Keyboard/mouse menu navigation, menu texture use, full gameplay presentation restoration and four nonblank local captures.
- Actual WWLOGO VQA playback, source/aspect checks, injected skip and return to menu presentation. The focused movie interposer exits after assertions; normal shutdown is separately verified by skirmish cases.
- Packaging refusal for a failed gate, the wrong executable or source edits after testing. Matching source fingerprints were also checked across Windows and Linux after fixing platform-dependent path ordering.

The optional virtual-controller device/mapping probe returns UNSUPPORTED because Batocera's SDL was compiled without that backend. It is never counted as a pass. The development-runtime probe passed virtual mapping/axis/button/disconnect behavior; physical mapping on the target remains a hardware check.

## Bugs caught and fixed in the isolated fork

The expanded contracts found that Linux legacy-font lookup called a stub Windows conversion API. Deterministic CP437/Windows-1252 mappings and Latin/punctuation fallbacks now pass the existing UTF-8 contracts. The table and its generator are retained.

The actual launcher then exposed map archives being missed under mixed-case Linux parent folders: the inherited fallback lowercased the entire path. The raw-file read fallback now locates the asset filename without changing its parent directory. A mixed-case folder/filename regression and all three real skirmish cases pass.

No original Android/ARM64 project was edited. All 1,293 original imported source hashes were rechecked. Controller, scaling, audio and save-structure implementations were retained; the save/version stamp remains 0.2.0.

## Remaining coverage

Physical GPU/display drivers, real controller mappings/deadzones/hotplug, audio-device output/synchronization, suspend/resume and long sessions still require the board. Wider campaign/cutscene coverage and historical ARM64/Android save fixtures also remain explicit follow-up coverage. A green automated gate qualifies the build for hardware testing; it does not claim every game path has been tested.

Screenshots, game files, generated saves and rootfs/runtime binaries remain in the private local lab. Shareable evidence consists of source, fingerprints and text/JSON logs. Packaging is source- and executable-bound; nothing in the workflow sends a build to a tester or creates a public release.
