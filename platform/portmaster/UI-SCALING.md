# OpenTS-ARM64 menu and cutscene scaling test — 29 November 2026

Build identifier: `20261129-ui1`. This follows the Pocket 6 fullscreen/resolution test from 28 November.

Menus now scale from their original 640x480 layout independently of the selected game resolution. Fullscreen cutscenes fit the available display using the movie's own aspect ratio. Black bars are retained where needed. Closing a menu or movie restores the complete game frame at the resolution selected in Display settings. Gameplay resolution, battlefield layout, sidebar, zoom setting, save stamp, and data/user paths are unchanged.

Mouse/touch conversion and controller cursor bounds follow the active menu view. Menu/movie pixels use a dedicated presentation texture so scaling does not clip the image on SDL's software renderer. The movie allocator also handles ungrouped codebooks without dividing by zero; the actual WWLOGO movie exposed that existing issue during native testing.

## Installation

Back up the existing `ports/opentsa/` folder. Extract the test ZIP into `ports/`, replacing `OpenTS-A.sh`, `opentsa/Game`, and the supplied support files. Keep existing `data/` and `user/` folders. The package contains no game archives, saves, controls, or saved display choices.

For a fresh installation, copy the complete Tiberian Sun / Firestorm game files into `ports/opentsa/data/`, with `TIBSUN.MIX` directly inside it.

## Display settings

Use **Options > Game Controls > Display** to select Auto, Native, Safe 640x480, a common size, or custom width/height. Exit and reopen after changing resolution. If the menu cannot be used, put `safe` on the first line of `opentsa/user/display.cfg` and relaunch.

## Pocket 6 checks

1. Try 1280x720 and 1920x1080. Confirm menus and buttons remain readable and centered, with no cropped edges.
2. Select buttons near each menu edge using both touch and the controller cursor. Check the Display and custom-number-entry screens.
3. Play a cutscene. Confirm the complete picture fits, proportions look correct, and skipping returns normally. Black bars can be correct for the movie's aspect ratio.
4. Return to gameplay and check that map coverage, unit size, sidebar, cursor, drag selection and zoom match the selected game resolution. Repeat opening/closing Options while zoomed.
5. Retest 800x480, the tester's preferred setting, and load an existing save. An R36S regression check is also needed.

Return `opentsa/opents.log` and photos of any remaining issue. One prior log is kept as `opents.previous.log`.

## Verification

Native and ARM64 Release builds passed. Renderer tests cover menu/movie cropping, a four-quadrant picture, aspect bars, input offsets, simulated 2x DPI, and restoration of the original game dimensions at 800x480, 1280x720 and 1920x1080. The previous display/cursor tests still pass.

The native 1080p Grand Canyon test rendered 360 frames, opened/closed the enlarged menus via mapped mouse events, restored the full gameplay frame, and exited normally. Screenshots were inspected. Actual WWLOGO playback decoded with audio enabled, scaled its 640x400 image to 1728x1080, accepted skip, and restored presentation; that focused harness exits after its playback assertions.

ARM64 was cross-built and checked for glibc 2.34 compatibility. This new build has not been run on the Pocket 6 or R36S in this session. Hardware input, all campaign movies/audio synchronization, suspend/resume and handheld save loading remain tester checks.
