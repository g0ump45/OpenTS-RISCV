# OpenTS-ARM64 display test 20261128-r1

Unpublished test for late fullscreen configuration on ROCKNIX. Hardware confirmation is pending.

Back up `ports/opentsa/`, then extract the test ZIP into `ports/`, replacing the launcher and engine. Keep existing data and `user/`; the ZIP contains neither game data nor saves/settings. Do not delete the existing installation. For a fresh installation, extract into `ports/` and copy the complete Tiberian Sun / Firestorm game files into `opentsa/data/`, with `TIBSUN.MIX` directly inside it.

The engine version and save structures are unchanged; loading existing saves still needs device verification.

The default layout retains a 480-pixel logical height, expands the battlefield width to the startup display aspect, and fits the complete frame into the current drawable with centered bars where needed. Resize events and output polling update presentation without reallocating engine surfaces during play. The cursor and zoom overlays use the same destination rectangle. Mouse/touch coordinates convert window units into drawable pixels, reject bars, and then convert into game coordinates.

Optional environment settings before launching:

```sh
OPENTS_LAYOUT=safe       # 640x480 logical frame, scaled with aspect preserved
OPENTS_LAYOUT=native     # native drawable layout if between 640x480 and 3840x2400, landscape, up to 8,294,400 pixels
SDL_RENDER_DRIVER=software
SDL_VIDEODRIVER=wayland  # only in an active Wayland session
SDL_VIDEODRIVER=x11      # only in an active X11/XWayland session
```

Native mode uses the startup drawable size and falls back to adaptive sizing when outside its supported range. Adaptive texture allocation falls back to 640x480 if allocation fails. Renderer creation falls back to software. Failed fullscreen window creation tries a display-size borderless window; a late compositor response does not cancel fullscreen. On ROCKNIX, the launcher prefers Wayland only when its socket exists and no SDL video driver was explicitly selected. An automatic Wayland initialization failure can retry X11 if DISPLAY is available; the game is never relaunched after a gameplay failure.

## Logging crash correction

The test also corrects eleven unsafe string arguments in existing PortMaster construction, production, placement, and attack diagnostic messages. A native skirmish reproduced a crash in the construction-complete logger because `%s` received a `TStringID` object instead of its character pointer. The calls now use `.c_str()`. Construction logic, simulation, and save structures are unchanged. This is not yet evidence that the tester's fresh-install failure has the same cause.

## Display menu and manual recovery

Open **Options > Game Controls > Display**. Choose Auto, Native Display, Safe 640 x 480, Common Sizes, or Custom Width / Height. Custom entry uses on-screen digits, selectable with the controller or touch. The menu shows the active and saved settings. Exit and reopen the game to apply a change; running matches are not resized internally.

Custom sizes must be landscape, at least 640 x 480, at most 3840 x 2400, and no more than 8,294,400 pixels. Large settings show more map and smaller interface elements, and can cost performance. Texture allocation failure falls back to 640 x 480.

If the menu is unusable, edit `opentsa/user/display.cfg` and put one of these on its first line:

```text
auto
safe
native
custom 1280 720
```

Use one line, then relaunch. Missing or invalid settings use Auto. The file is created only when you save a display choice; installation never replaces it. Writes replace the setting atomically. `OPENTS_LAYOUT` is an optional launcher override and takes priority over this file; unset it to use the menu setting. A custom size controls the internal game layout, while fullscreen presentation follows the actual SDL drawable.

## Completed desktop checks

Native and ARM64 Release builds passed. Native software/dummy SDL checks passed for late resizing, aspect preservation, pointer mapping, a scaled transparent cursor, custom/native layouts, and safe recovery. Settings/launcher tests passed, including save-folder preservation.

The final native Grand Canyon skirmish passed 300 rendered frames, three forced resizes, opening both Display and Custom Resolution screens, and normal exit with status 0. Both menu screenshots were visually inspected. The logging crash described above was fixed before this passing run.

ARM64 was cross-built and checked for glibc 2.34 compatibility; it was not executed on a handheld or under QEMU in this session. Real ROCKNIX fullscreen/input, R36S operation, and handheld save loading remain unverified. Keep v0.2.1 unpublished until hardware feedback and the pending tester log are reviewed.

## Tester checks

1. Confirm startup menu fills the display, retaining correct proportions. Bars can be expected on portrait or mismatched aspect ratios.
2. Start a skirmish and check battlefield, sidebar, menu placement, cursor edges, button presses, and right-stick panning.
3. Tap the center and all four edges; drag-select while zoomed and unzoomed. Touching a bar should not issue an order. Release a drag outside the game area and check that the button releases.
4. Open Options, return to play, suspend/resume if supported, and check display and touch alignment again.
5. Load an existing save, create a separate new save, exit normally, and verify return to the frontend.
6. Choose a common and a custom resolution, reopen the game, verify the active size, and return to Auto. Test `safe` recovery through the file.
7. Repeat basic startup/gameplay on the R36S. Test a fresh installation separately with complete game data.

Return `ports/opentsa/opents.log` after the test, plus device/firmware and a photo of any remaining sizing issue. One prior log is retained as `opents.previous.log`. The log identifies this build, launcher setup, SDL version/backend/renderer, window size, drawable size, viewport, frame/destination rectangles, startup errors and exit status. The pending tester log is still needed to diagnose the original fresh-install failure.

SDL distinguishes window coordinates from drawable pixels: [SDL_GetRendererOutputSize](https://wiki.libsdl.org/SDL2/SDL_GetRendererOutputSize). The presenter explicitly resets the viewport to the complete drawable: [SDL_RenderSetViewport](https://wiki.libsdl.org/SDL2/SDL_RenderSetViewport).
