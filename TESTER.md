# OpenTS-RISCV save/load and loading-screen test - 4 December 2026

Private experimental Batocera v44 / VisionFive 2 build. No game assets included.
Close the game and extract into `/userdata/roms/ports/`, replacing the supplied
files. Keep your data and saves. If permissions need restoring, use:

```sh
chmod +x /userdata/roms/ports/OpenTS*.sh
chmod +x /userdata/roms/ports/opents-riscv
chmod +x /userdata/roms/ports/opents-riscv/Game
```

Refresh Ports and launch **OpenTS-RISCV**. Keep **SDL 256** and **1024 x 576**.
The main launcher defaults to SDL 256; existing display settings are preserved.

1. Start a GDI and a Nod mission. Check the green loading text sits inside its
   black display area on both loading screens.
2. During a minimap transmission, create a NEW save with this build.
3. Quit to the main menu, load that save, and check the movie resumes near the
   saved point with animation and speech, then finishes and restores the radar.
4. Also quit/reopen the game and load the same save again.
5. Check Options pause/resume, later transmissions, ordinary saves and audio.
   Compare remaining stutter against the previous build at the same settings.

Older saves should still load, but older mid-cutscene saves never recorded the
movie name/frame, so this build cannot recover that missing information. Keep
original saves; use a new filename for this test.

Return the newest logs in `/userdata/saves/opents-riscv/logs/`, naming the mission
and any remaining movie, loading-text or audio problems. Do not send game assets
or saves unless needed for investigation. No public release is authorized.
