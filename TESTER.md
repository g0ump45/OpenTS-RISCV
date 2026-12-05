# OpenTS-RISCV feature-parity test — 5 December 2026

Private experimental Batocera v44 / VisionFive 2 build. No game assets included.
The approved December 4 package remains the rollback baseline.

Close the game and extract into `/userdata/roms/ports/`, replacing supplied files.
Keep `opents-riscv/data` and `/userdata/saves/opents-riscv`. If needed, run:

```sh
chmod +x /userdata/roms/ports/OpenTS*.sh
chmod +x /userdata/roms/ports/opents-riscv
chmod +x /userdata/roms/ports/opents-riscv/Game
```

Refresh Ports and launch **OpenTS-RISCV**. Keep **SDL 256** and **1024 x 576**.
Existing display settings and controller mappings are preserved. The touch
shortcut panel starts hidden for controller users.

## First checks

1. Play the same GDI mission. Check audio, minimap movies and loading text.
2. Create a NEW mid-transmission save; load it from the main menu and after
   restarting. Check animation, speech and radar restoration.
3. Check Nod loading text, ordinary saves, menus and controller controls.
4. With a mouse, test wheel zoom over the battlefield and wheel scrolling over
   production icons. Check unit visibility while firing and panning.

## Multiplayer

Use this build on both RISC-V devices, or the latest Android
`OpenTS-A-Game-Rules-Text-Fit-Test.apk`. Earlier APKs labelled v1.4.2 can still
use an older lobby protocol. Everyone needs protocol 11 and matching game data
and game selection. Full cross-device matches still require hardware testing.

1. Try LAN hosting/joining, sides, colours, teams, map preview and distinct starts.
2. Try a spectator seat. Map capacity limits the lobby, up to eight seats.
3. Change Game Rules and check everyone must Ready again. House Rules record
   player agreements; they do not enforce restrictions.
4. Start a match, issue orders from both devices, use chat and open Options.
   Check the other player's match keeps running. Surrender or finish the match.
5. Return to the menu and repeat with a fresh lobby. Report any mismatch/desync.
6. Try Internet public/private rooms, room codes, profiles/statistics and chat
   mute/report draft. Relay rooms avoid port forwarding; direct IP remains available.

Chat reports save `/userdata/saves/opents-riscv/chat-report.txt`; nothing is sent.
Public room/profile actions contact the same services configured in Android.

## More Features

Open **Options > Game Controls > More Features** for touch settings and guide,
English/German/French/Spanish selection, data import/download and updates.

Languages need matching game data and a restart. Spanish translation credit:
nacho-arg. Data setup and updates require returning to the main menu. Use a spare
data installation for setup tests; downloads can be several GB. Imports exclude
saves, settings and executables. Updates are checked and staged with a checksum,
then installed on the next launch with a backup. Startup checking is off by default.
This work publishes no public stable release.

The helper uses Batocera's existing Python 3, TLS and archive libraries; no system
libraries are replaced. For first-run setup without game data, use terminal/SSH:

```sh
OPENTS_USER_DIR=/userdata/saves/opents-riscv \
OPENTS_DATA_DIR=/userdata/roms/ports/opents-riscv/data \
python3 /userdata/roms/ports/opents-riscv/support/opents-platform.py --setup
```

Return the newest logs from `/userdata/saves/opents-riscv/logs/`, naming missions,
features and devices tested. Keep profile credentials, assets and saves private.
No public release is authorized.
