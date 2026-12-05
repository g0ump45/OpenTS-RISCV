# Pre-hardware test lab

This lab runs the game and portable regression tests against the **userspace from the tester's exact Batocera v44 JH7110 image**, not the Ubuntu development libraries. It produces an HTML report, a machine-readable gate result and a log per check. It never sends a build or publishes a release.

On this PC, double-click **Run Pre-Hardware Tests.cmd**. It opens the local report after a successful run; failure details stay in the console and `.local/prehardware-latest/report.html`. A second Windows launch is refused while a run is active. The first run downloads the 2.23 GB image and extracts it; later runs reuse the pinned image and incrementally rebuild the current source. Keep at least 25 GB free for the image, extracted runtime, private test data and reports.

## What runs

- Exact Batocera loader/library resolution for the tested Game executable.
- Display/resize/HiDPI, menu/movie-region and input-coordinate assertions.
- Real save-file read/write, compressed content, overwrite and corrupt-file refusal tests; autosave slot/timing contracts.
- A live skirmish quick-save and quick-load through isolated F5/F9 hotkeys; a valid save file and the engine's successful load-completion marker are required before gameplay resumes and exits.
- Audio decoding, cache, ring, handle, level, mixer, stream and event-pool regression tests, including synthetic sound and deterministic null-device rendering.
- LCW/LZO block compression, golden movie-delta decoder output, UTF-8/font mapping and priority-queue contracts.
- Required synthetic SDL controller button/axis event delivery. A separate virtual-device mapping/analog/disconnect probe is reported as unavailable because this image was built without SDL virtual-joystick support; it is never reported as a pass.
- The actual Bash launcher and a full-engine Grand Canyon skirmish at logical game resolutions 800x480, 1280x720 and 1920x1080; each must present 60 frames and exit with status 0. `--frames` increases the run length.
- Injected keyboard/mouse menu navigation at 1080p; it must show the 640x480 menu presentation and restore the full gameplay frame.
- Actual WWLOGO VQA playback through the game, source/aspect-ratio checks, an injected skip and return to menu presentation. This focused playback harness exits after its assertions; normal engine shutdown is checked by the skirmish cases.
- Four local game/menu captures, checked for successful nonblank output and available for human visual review.

Every required check must pass. Missing binaries, unavailable launcher emulation, timeouts, missing success markers and nonzero exits fail the automated gate. The optional virtual-device probe uses an explicit UNSUPPORTED result, while controller event delivery remains mandatory. Logs and reports identify the image hash, Game/test-binary hashes, source fingerprint, QEMU version and CPU model. Private game files and screenshots stay in the local lab, outside Git uploads.

The image's production GPU libraries are PowerVR-specific and it has no dummy display driver. Graphical tests therefore use an explicit, separately fingerprinted Ubuntu Mesa softpipe layer with the image's actual SDL2 library and a host headless Weston compositor. Batocera's original system libraries are left intact; the extra graphics layer exists only under the private lab directory and is never included in tester packages. Full-game cases render into a 640x360 window for practical emulation speed while keeping the requested logical resolution. Synthetic display tests also check larger output sizes and exact pixels. This is not a test of the production PowerVR/KMS driver.

## Reproducible image

The supplied mirror directory identifies `batocera-jh7110-44-20261122.img.gz`:

https://mirrors.o2switch.fr/batocera/jh7110/stable/last/

The lab retrieves that exact filename over HTTPS, checks byte ranges and ETag during download, verifies gzip while unpacking and records SHA-256 fingerprints for the image and its SquashFS filesystem. The directory provides no publisher checksum, so the local SHA-256 pins the retrieved bytes rather than claiming independent publisher-hash verification. The cached image can be reused offline. An image update must use a fresh lab directory; a newer `last` image is not silently substituted.

The image is read as a file. No physical disks are written or mounted, and no firmware/init scripts are booted. The Batocera filesystem is extracted into `/opt/opents-riscv-20261130/batocera44/rootfs`. A static RISC-V QEMU process runs inside a chroot using only that filesystem's libraries. Guest tests run as the unprivileged `nobody` user. The CPU model is `sifive-u54`, a conservative RV64GC execution baseline; it is not a complete VisionFive 2 model. The syscall kernel is still the host WSL Linux kernel.

## Linux commands

Install the cross compiler/sysroot using `scripts/bootstrap-ubuntu24.sh` and build once with `scripts/run-wsl-build.sh`. The additional official Ubuntu packages needed for this lab are `mtools`, `squashfs-tools`, `qemu-user-static` and `weston`. The RISC-V static binfmt handler must be enabled for the actual Bash launcher and child utilities; the runner reports a blocker if it is absent.

```sh
sudo python3 scripts/batocera-lab.py prepare --lab /opt/opents-riscv-20261130/batocera44
sudo python3 scripts/prepare-software-graphics.py --lab /opt/opents-riscv-20261130/batocera44 --sysroot /opt/opents-riscv-20261130/sysroot
sudo bash scripts/build-prehardware.sh
sudo python3 scripts/run-prehardware.py \
  --lab /opt/opents-riscv-20261130/batocera44 \
  --build /opt/opents-riscv-20261130/source/build-riscv64 \
  --data '/mnt/f/OpenTS-A Portmaster/data'
```

`OPENTS_TEST_DATA_DIR` changes the private data source for the one-click script. `OPENTS_BATOCERA_LAB` selects a separate lab directory. Test builds need their matching `lab-bin` and `portmaster` harnesses, not just a Game executable.

`scripts/package-tester.py` now refuses a failed gate, a report for a different executable, or source changes after testing. A successful report does not send anything automatically. The initial tester ZIP remains a historical baseline; it must not be confused with the newly tested build's SHA-256.

## What a green report does not establish

The automated gate qualifies a build for real-hardware testing; it is not a claim that every game path has been exercised. The live quick-save/reload case covers one fresh skirmish, not historical ARM64/Android saved games or every saved scenario. Campaign progression, representative actual cutscenes and visual review of the captures need additional manual evidence. Synthetic controller events prove event delivery, not every engine action or physical mapping.

The lab cannot reproduce the board's GPU/KMS/HDMI drivers, physical controller deadzones/hotplug, audio-device quality/synchronization, suspend/resume or long-session behavior. Those remain explicit hardware checks. EmulationStation/board startup integration is not established by booting this userspace. Nothing in the runner creates a public release or sends files to a tester.

## Minimap cutscene coverage (3 December 2026)

`support/verify-sidebar.py --label after-fix --stall` runs the same built Game
against the image's libraries with SDL 256, SDL 512 and sound off. An opt-in
engine probe queues the actual privately owned GDI01_SB movie twice through
the radar path at 1024x576. Each clip must reach at least frame 110 of 116,
produce changing decoded pixels, complete normally, clear the queue and leave
movie mode. Sound-on cases must submit non-silent decoded PCM from both clips.
The probe also delays a game frame for two seconds while audio keeps running.
Images remain under `.local/sidebar-visuals`; reports and text logs are shareable.
This is not audible HDMI output validation or proof of the exact board failure.

The main launcher defaults to SDL 256. A new display.cfg uses 1024x576; existing
settings are preserved. The legacy audio and comparison shortcuts remain.
Packaging additionally refuses a missing, failing or mismatched sidebar report.
The movie clock has regression checks for zero-position starvation, monotonic
recovery and pause/resume. Shared VQA loader/feeder bookkeeping is synchronized;
the feeder uses try-lock so closing a movie cannot deadlock while detaching it.
An eight-second no-frame guard closes a stalled sidebar clip and restores the
radar; a recovered/aborted clip is reported as a failure by the log checker.

## Save/load and loading text coverage (4 December 2026)

`support/verify-resume-loading.py` saves during the actual sidebar movie at frame
35, then starts a fresh Game process and loads that save. It requires a populated
restored image, non-silent decoded PCM, advancement through frame 116 and radar
restoration. It also loads a save made by the previous build and checks GDI and
Nod loading text coordinates at 1024x576. Private captures allow visual review;
game images and saves are excluded from uploads. Packaging requires all five
cases to pass for the exact executable being packaged.

New saves include optional movie filename, frame and volume fields without
changing the existing world-save format. Old saves remain readable; older
mid-movie saves lack the metadata needed to reconstruct their missing movie.
The loader silently rebuilds delta frames and the audio decoder's history before
resuming. The audio feeder also waits for fresh source blocks instead of eagerly
filling queued audio with repeated blocks. Emulator underrun counters and dummy
audio output cannot establish audible smoothness on the board.

## Android parity coverage (5 December 2026)

The separate checkout OpenTS-RISCV-parity builds under
`/opt/opents-riscv-parity-20261205/source`, preserving the approved build tree.
Staging compares contents and refreshes timestamps for changed inputs. The first
parity build was cleaned after detecting stale incremental objects.

New RISC-V regressions cover eight-player lobby/rules state, shortcuts, language
resources, hardware text and network timing/jitter reserve. Assertions remain
enabled for imported assertion-based tests.

`support/verify-parity.py` runs 14 platform tests on the host and again in the
image's RISC-V Python. Synthetic private fixtures exercise data-only imports,
traversal/link refusal, rollback, CRC/SHA checks, raw compression and libarchive
fallback, localized ZIPs, archive allowlists, saved profiles, room filtering,
report drafts, WebSocket framing/handshake and update preservation.

The real Game tests its native Python bridge. A live secure relay probe joins
two self-owned, unlisted peers and exchanges lobby/gameplay channels without
creating public profiles or listings. The extracted image uses the host's lab
resolver in `/run/resolv.conf` because DHCP has not run; no library is replaced.
Unavailable external networking is explicitly unsupported, never a match pass.

SDL finger injection checks pinch, camera pan, second-tap selection and release.
Seventeen scripted menu transitions render the new menus, rules and map preview
and check button bounds. Captures remain private for visual review. Scripted
choices do not establish physical input quality.

Packaging also requires a matching feature report and exact helper hashes. The
earlier movie/save/loading/audio gate remains mandatory. Full device matches,
physical input and HDMI audio need hardware testing. Bulk downloads are checked
with pinned metadata and decoder fixtures; no multi-GB download success is claimed.
