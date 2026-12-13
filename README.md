# OpenTS-RISCV

**OpenTS-RISCV** brings *Command & Conquer: Tiberian Sun* and its *Firestorm* expansion to RISC-V Linux, targeting **StarFive JH7110 / VisionFive 2 with Batocera v44**. It’s a free, unofficial port of [OpenTS](https://github.com/OpenTS-Developers/OpenTS), maintained by **GEARS0FUMP45**, alongside [OpenTS-A for Android](https://github.com/g0ump45/OpenTS-A).

Play the original campaigns and skirmishes with a controller or a mouse and keyboard. Multiplayer includes LAN matches and experimental public lobbies, with room codes, chat, player profiles and match history.

**Co-Commanders** is a campaign co-op mode where two players share a faction while using independent cameras and colour-coded selections. Check the release notes for available missions, matching builds and testing limits.

## Install on VisionFive 2 / Batocera

1. Use the **riscv64 Batocera v44 JH7110 image** for VisionFive 2.
2. Get `OpenTS-RISCV-controls-20261212-r2.zip` from the [Releases page](https://github.com/g0ump45/OpenTS-RISCV/releases) or the supplied tester package. This latest build is an **unpublished draft**; only authorised reviewers can access its release downloads until it is published.
3. Extract the ZIP into **`/userdata/roms/ports/`**, keeping `OpenTS-RISCV.sh`, the audio launchers and `opents-riscv/` together.
4. Copy a complete Tiberian Sun installation into **`/userdata/roms/ports/opents-riscv/data/`**, with `TIBSUN.MIX` directly inside `data`. Include Firestorm data to play the expansion. Copy the game files themselves, rather than another enclosing installation folder.
5. Refresh Ports and launch **OpenTS Audio SDL 256**. The normal **OpenTS-RISCV** launcher also defaults to SDL 256.

Game data is not included. Keep the complete installation’s filenames and directory structure; one MIX file alone is not enough. Campaign movies are optional, but both multiplayer peers should use matching content.

If the launcher or engine needs executable permissions, open a terminal and run:

```sh
cd /userdata/roms/ports
chmod +x "OpenTS-RISCV.sh" "OpenTS Audio SDL 256.sh" opents-riscv opents-riscv/Game
```

For updates, close the game, back up saves and extract the new ZIP into the same Ports folder. Replace the supplied program files while keeping `opents-riscv/data/` and **`/userdata/saves/opents-riscv/`**, where saves and settings are stored.

## Recommended audio and display

Keep **SDL 256** and **1024 × 576** recommended for VisionFive 2. This combination gave the best tester results for smooth audio and minimap movies.

Change resolution under **Options → Game Controls → Display**, then restart the game. The launcher creates the recommended setting for a fresh installation and preserves an existing `display.cfg`. Other audio launchers are available for comparisons and diagnostics.

The port retains the minimap-movie save/load resume, radar restoration and loading-screen text fixes. The latest controls revision still needs hardware acceptance. QEMU checks use software graphics and dummy audio and do not establish real VF2 GPU or HDMI-audio performance.

## Controller and mouse controls

| Control | Action |
| --- | --- |
| Left stick / D-pad | Move the cursor |
| Right stick | Pan the battlefield |
| A | Select, issue move/attack orders or confirm a button |
| Hold A and move the cursor | Draw a selection box |
| B | Cancel, right-click or go back |
| X | Select units of the same type |
| Y | Attack-move at the cursor |
| L1 / R1 | Zoom out / in |
| Select / Back | Open groups and base controls |
| Start | Open Options |

These are SDL controller button names; physical labels and firmware mappings can differ. Open **Options → Game Controls** to remap buttons and adjust cursor speed. Mouse and keyboard input are also supported, including drag selection and mouse-wheel zoom.

The tactical panel has **Menu | Base | Info** above **Groups + | Orders +**. Expand Orders for Attack Move, Stop, Guard, Deploy and Cancel. Press **Info**, then choose a build icon or an owned unit; holding a production icon does not open information.

Open **Menu → Game Controls → Tactical Buttons / Help** to adjust button size, spacing and top/bottom/hidden placement, or open help. The guide appears only when requested.

## Multiplayer

For LAN, connect both devices to the same network and open the LAN menu. For public games, open **Internet**, choose **Host Lobby → Public** on one device, and **Browse Public Rooms** on the other. Wait for both players to appear and select Ready before starting.

Cross-platform play with Android, PS4 and the other Linux port requires matching **protocol 13** builds and the same game data, maps and expansion selection. The corrected Android **1.4.4, version code 47** includes its public-lobby configuration. Older protocol 11/12 builds are incompatible.

Public lobbies are experimental. Physical four-platform matches and the previously reported Android desync still need tester confirmation; matching protocol numbers alone do not guarantee a desync-free game.

## Reporting a problem

Please [raise an issue](https://github.com/g0ump45/OpenTS-RISCV/issues) with the Batocera version, ZIP filename, selected audio launcher, resolution, mission/map and steps to reproduce the problem. For multiplayer, include the other builds and which device hosted.

Attach the newest **`/userdata/saves/opents-riscv/logs/startup-*.log`** after closing the game. Include a photo for display problems. The [tester guide](TESTER.md) has movie/save checks; its dated build references describe earlier milestones.

## Building from source

Use the corresponding **source ZIP attached to the same release or draft** as your executable. For this build it is `OpenTS-RISCV-controls-20261212-r2-source.zip`; release snapshots can contain changes ahead of the default branch.

See the [pre-hardware test guide](PREHARDWARE.md) for the prepared Batocera/QEMU lab, coverage and limits. It does not replace physical-device testing.

## Support

Support is optional. All features stay free. Donations do not buy game files or content. Support development on [Ko-fi](https://ko-fi.com/gears0fump45) or [GitHub Sponsors](https://github.com/sponsors/g0ump45). You can also find **Support Development** under **About OpenTS-A** in the game.

## Special thanks

A big thank-you to **Mark Feuerborn** for his ideas, suggestions, testing and bug reports across the OpenTS ports. His detailed logs and screenshots have helped improve controls, display scaling, minimap movies and cross-platform multiplayer.

Mark also ported **Dune II to an ESP32 microcontroller**. Check out his project on [Mark Feuerborn’s GitHub](https://github.com/MarkFeuerborn).

## Credits and licence

Thanks to the [OpenTS developers](https://github.com/OpenTS-Developers/OpenTS) for the engine behind this port.

**Westwood Studios** created Tiberian Sun and Firestorm, and **Electronic Arts** published them. This is an unofficial community project, independent of Electronic Arts. Game names and assets belong to their respective rights holders.

See [LICENSE.md](LICENSE.md) for GPLv3 and additional terms, and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for dependency credits and licences.
