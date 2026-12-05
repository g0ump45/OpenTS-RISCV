# Android parity validation — 5 December 2026

Android source f8ca22e; isolated branch android-parity-20261205. The approved December 4 build and Android source are preserved. Recommended SDL 256, 1024 x 576.

Tested Game SHA256: 2d5e8adce19864efca5661c680eb6890c5a946c337103dfd8d3d687abf85e455.

- Main automated gate: 41 PASS, one optional controller-backend check unsupported in the emulator.
- Sidebar integration: SDL 256, SDL 512 and sound off all PASS.
- Movie save/load, legacy save and GDI/Nod loading screens: five PASS.
- Full movies: SDL 256 and SDL 512 PASS.
- Feature parity: six PASS, including host and actual Batocera Python fixtures, native request bridge, two private live relay peers, injected SDL touch and 17 rendered feature menus.
- Package rejection guards, four launchers, permission repair, save/display preservation and 17 tester-log checks PASS. The log tests initially used an unsuitable module invocation; direct script execution passed.

The main gate's first packaging check lacked the ignored local Game fixture. The tested native binary and source fingerprint were verified unchanged; copying that binary and retrying only the packaging contracts passed. Original failure evidence and retry metadata are retained.

One initial sidebar run timed out at 360 seconds despite completing movie/radar assertions. A debugger run completed those assertions but ended with a debugger trap, so is not counted as a pass. Without any source changes, a clean uninstrumented SDL 256 run passed in 178.64 seconds, compared with 179.89 seconds for the approved binary. The slow result did not reproduce; its cause is undetermined. All diagnostic records are retained.

Tests use the supplied Batocera v44 image userspace under QEMU with a lab-only software renderer and dummy audio. They do not reproduce the board kernel, GPU, physical sound, controllers or full cross-device multiplayer matches. Large downloads and update installation use synthetic private fixtures; no public release was created. Hardware validation is still required. New multiplayer requires the latest Android Game Rules Text Fit test APK (protocol 11).
