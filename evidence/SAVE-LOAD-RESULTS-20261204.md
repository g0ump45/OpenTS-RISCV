# Save/load, loading text and audio update — 4 December 2026

Private experimental build for Batocera v44 JH7110 / VisionFive 2. Recommended
settings remain SDL 256 and 1024x576. No public release or game assets included.

## Changes

- New saves retain the current and queued minimap movie names, frames and volume
  in optional fields. Loading rebuilds delta-image and audio-decoder history,
  then resumes the movie and restores the radar when it finishes. World-save
  serialization is unchanged. Older saves load, but an older mid-movie save
  cannot recover movie metadata that was never recorded.
- Corrected archive-relative movie seeking, valid seek-to-zero handling and a
  signed error result on 64-bit systems. Restored movies are opened sequentially
  to preserve ownership of their soundtracks.
- Centered loading-text coordinates with the 640x400 background used at
  1024x576. GDI and Nod now place the green text inside their monitor area.
- The audio feeder waits for a fresh source block instead of eagerly generating
  repeated blocks. Added repeat/underrun diagnostics. No audible hardware
  improvement is claimed from a dummy-audio emulator test.

## Actual verification

Main run `20261204T213316Z-2956d3017c54`: 36 PASS, one optional virtual-controller
capability UNSUPPORTED. All required checks passed using the exact extracted
Batocera image, QEMU sifive-u54 and an explicitly recorded lab software GPU.

Game SHA256: `2956d3017c54229de79f4ea3a4d906ea98c13e2aa5efe4f5e1e1b5f69ea54276`.
The reports bind the executable to the compiled source fingerprint.

Real sidebar movie GDI01_SB.VQA played twice in SDL256, SDL512 and sound-off
profiles, including a deliberate two-second late render. All six clips reached
116/116 frames and cleared the movie state. Sound-on profiles submitted
non-silent decoded PCM and recorded zero repeated blocks. QEMU still reports
audio underruns and does not establish hardware audio smoothness.

The first SDL512 run timed out at 240 seconds during extra gameplay rendering
after both movie/radar assertions had passed. Its receipt and log remain under
`sidebar/timeout-20261204`. The same executable passed playback, all 240 rendered
frames and normal shutdown in 201.73 seconds on retry with a 360-second limit.
The consolidated sidebar receipt identifies that retry explicitly.

Five resume/loading checks passed: save at movie frame 35; fresh-process load
with a populated image, non-silent decoded PCM and completion at frame 116;
load a previous-build save; GDI loading text; Nod loading text. Restored movie
and both loading-screen captures were inspected visually and remain private.
These probes use the real engine load API rather than a simulated save parser.
Main-menu load code was also inspected for subsequent movie-state clearing.

Early development receipts are retained: direct seeking initially failed for
archive members, then counter-only playback tests missed corrupted delta
images. The final probe requires a populated first resumed frame, and private
visual inspection confirmed the correction.

The log analyzer's 17 tests passed. Packaging rejection checks cover missing,
wrong-executable and failed sidebar/resume reports. Full-screen SDL playback,
skip and menu restoration results are recorded in `audio-comparison/report.json`.

## Remaining hardware checks

The tester must make a NEW mid-transmission save, load it from the main menu
and after restarting, check animation/speech timing, later transmissions,
Options pause/resume and radar restoration. Compare audio at the same settings.
Physical HDMI audio, PowerVR rendering, controllers, long sessions and broad
campaign coverage remain hardware tests. Existing ARM64/Android projects were
not edited. Private images, owned assets and test saves are excluded from upload.
