## What's new

### Campaign playback and Co-Commanders

- Campaign intros and briefings now play before the loading screen when mission details are available. Loading artwork follows the campaign faction.
- Fixed a possible co-op desync when selecting units. All commanders now run mission triggers on the same game frame.
- Added extra logging to help track down any remaining desyncs.

### Co-op and battlefield controls

- **Co-op Skirmish** lets up to four commanders share a base and fight computer opponents.
- **Co-Commanders 2.0** adds an optional **Assign responsibilities** lobby rule. Decide who handles what before the mission starts.
- **Battlefield Controls 2.0** adds a customisable command wheel and formation orders. Loop patrols, undo a waypoint or hide routes without stopping units that are following them.

### Radar and stability

- Improved minimap tracking, attack alerts and camera positioning. Fixed radar memory handling when reloading maps.
- Fixed an interface freeze when the cursor changes size. Thanks to the [reporter of ARM64 issue #2](https://github.com/g0ump45/OpenTS-ARM64/issues/2) for the patch.

### Russian language and installation

- Extract **OpenTS-RISCV-v1.2.zip** into your installation folder. Keep your data and saves. Start **OpenTS-RISCV.sh**.
- Copy your Russian game files into `opents-riscv/data`, select **Russian** under Game Language and restart.
- Russian support includes Cyrillic fonts, menu translations, mission text and save names. Russian requires your own files. Voices and movies depend on those files, and some new labels remain in English.
- Thanks to [BaikalMine](https://github.com/BaikalMine) for the [Russian language contribution](https://github.com/g0ump45/OpenTS-A/pull/7).

### Cross-platform multiplayer

Use matching game data and **Android v1.4.7, ARM64 v1.1, RISC-V v1.2 or PS4 v1.2**. These versions use protocol 13. Earlier protocol 12 builds cannot join.

A full match on all four devices still needs testing.

**Public lobbies are experimental**

I'm using a free hosting service right now, if anyone would like to support my work and help improve that would be appreciated.
My donation links are [Ko-fi](https://ko-fi.com/gears0fump45) or [GitHub Sponsors](https://github.com/sponsors/g0ump45)

**Please raise any issues and I will take a look into them as soon as possible**

**Thankyou to Mark Feuerborn for all your suggestions, ideas, testing and bug reports.
Please go check out [Mark Feuerborn's GitHub](https://github.com/MarkFeuerborn) for his port of Dune II to an ESP32 microcontroller**