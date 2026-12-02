# OpenTS-RISCV private experimental test

Audio comparison package (2 December 2026): follow `AUDIO-TEST.txt` for the four named SDL 256, SDL 512, Sound Off and Original launchers. Close the game, extract over the existing Ports installation, and keep the existing data and saves. The main launcher keeps original audio by default and attempts to restore the bundled Game executable permission if extraction lost it.

Target: Batocera v44 stable, riscv64, JH7110 / VisionFive 2. This is an experimental port. The pre-hardware report distinguishes exact-image CPU/library checks, lab software-graphics checks and the physical hardware checks still needed.

Extract into `/userdata/roms/ports/` so `OpenTS-RISCV.sh` is beside `opents-riscv/`. Ensure the launcher and Game have execute permission. Supply your own Tiberian Sun files in `opents-riscv/data/`, with TIBSUN.MIX directly inside it. No proprietary assets are included.

The launcher uses `/userdata/saves/opents-riscv` for settings and saves. Existing ARM64/Android saves are never moved or overwritten. To test an existing save, copy it into this new directory; cross-port save loading still needs testing. The engine save stamp remains 0.2.0.

Run the launcher from Ports. Return the new file under `/userdata/saves/opents-riscv/logs/`, your Batocera version, display resolution, controller model, and whether menus, cutscenes, a skirmish, audio and save/reload work. Logs include display session variables; review them before sharing. Do not send proprietary data or saves by default.

For a renderer comparison, launch once with `SDL_RENDER_DRIVER=software`. Set `OPENTS_DIAGNOSTICS_ONLY=1` to gather startup information without running the engine. Neither option changes global Batocera settings.

The development runtime is Ubuntu RISC-V, not a Batocera SDK. This executable requires GLIBC 2.38 and GLIBCXX 3.4.31, as well as SDL2. The package does not replace Batocera's system libraries or bundle its own libc. If startup reports missing libraries or GLIBC/GLIBCXX versions, return that log: a rebuild against the matching Batocera SDK is needed. QEMU cannot establish compatibility with the board's GPU, physical controllers or audio device.
