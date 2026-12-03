# OpenTS-RISCV private minimap cutscene test - 3 December 2026

Close the game and extract this ZIP into `/userdata/roms/ports/`, replacing the
supplied files. Keep your existing `opents-riscv/data/` and saves. No game assets
are included. The `Game` executable belongs directly in `opents-riscv/`.

If permissions need restoring, run in Batocera's terminal or through SSH:

```sh
chmod +x /userdata/roms/ports/OpenTS*.sh
chmod +x /userdata/roms/ports/opents-riscv
chmod +x /userdata/roms/ports/opents-riscv/Game
```

Refresh the Ports game list and start **OpenTS-RISCV**. The main launcher now uses
SDL audio with the recommended 256 ms queue. Keep **1024 x 576** in Options.
Fresh settings use that resolution; an existing display setting is preserved.
The named SDL 256 / SDL 512 / Original / Sound Off launchers remain available
for comparison and share the same data, settings and saves.

Replay the same mission where the minimap movie froze. Please check:

- The minimap movie continues animating and its speech can be heard.
- It finishes and the radar/minimap returns, with no frozen image left behind.
- A later transmission also plays correctly.
- Opening/closing Options during a transmission resumes playback correctly.
- Saving/loading and quitting/reopening still work.

Return the new startup logs from `/userdata/saves/opents-riscv/logs/`, noting the
mission, any remaining sound delay/choppiness, and whether the minimap problem
is gone. Do not send game assets or saves unless specifically needed.

Target: Batocera v44 JH7110 / VisionFive 2. Private experimental build, no public
release. Exact-image/QEMU checks cannot establish real HDMI audio quality,
physical controller behavior or real-board performance. Existing ARM64/Android
projects are separate; the save/version stamp remains 0.2.0.
