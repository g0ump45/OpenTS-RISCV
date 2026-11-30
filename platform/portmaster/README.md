# OpenTS R36S handheld check

This diagnostic identifies the firmware and user-space ABI, then checks whether
the device can display an RGB565 frame, read an SDL controller, and play a tone.
Its two executables use the firmware's SDL2 library. It needs no game files.

Download the OpenTS-R36S-Check artifact from the PortMaster handheld check
workflow on the portmaster branch. Extract the inner ZIP into the handheld's
Ports directory so the launcher and opents-r36s-check folder sit beside each
other. Refresh the Ports list and start **OpenTS R36S Check**.

A green frame with a yellow square should appear, with a short tone at startup.
Move the square with the left stick and D-pad. Press several face buttons and
then Start to exit. The check also exits after 30 seconds. Keep
opents-r36s-check/check.log and note whether the square moved, the sound played,
and the frontend returned.

For identification alone, copy only the launcher into Ports. It writes firmware
and ABI information to check.log before checking for a matching executable.

## First test target

Use the R36S running dArkOSRE for the first hardware run. Try the AArch64
build first on a 64-bit user space. Keep the armhf build for firmware with
a 32-bit user space. The launcher logs the ABI, firmware and device-tree
identity so that the test result applies to the exact unit that ran it.

## Build the diagnostic locally

With the SDL2 development package installed, run from the repository root:

```sh
cmake -S platform/portmaster -B build/handheld-check
cmake --build build/handheld-check
```

The diagnostic and the Linux engine frontend share the RGB565
presenter in video.c. The diagnostic can build independently of the engine
and its graphics dependencies.

## Configure the experimental engine target

The engine target uses Clang's Microsoft property support and needs SDL2
development headers, pkg-config, CMake 3.23 or later, and the pinned miniaudio
submodule. From the repository root:

```sh
git submodule update --init thirdparty/miniaudio
cmake -S . -B build/portmaster -DOPENTS_PORTMASTER=ON \
  -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/portmaster --target OpenTS
```

The offline engine builds independently of bgfx. Its SDL video backend keeps a
480-pixel game-frame height and widens the battlefield to match the handheld's
display ratio, with a 640-pixel minimum width. A successful build alone does not
verify game startup on an R36S.

## Test the engine on dArkOSRE

1. Run **OpenTS R36S Check** first and keep its log. The experimental engine
   workflow packages a 64-bit ARM build using Debian Buster (glibc 2.28).
   The package includes the LLVM C++ runtime. The target firmware supplies SDL2 and glibc; the ARM64 binary is built against glibc 2.28 to support older handheld firmware.
2. Download the **OpenTS-A-R36S-Test** workflow artifact and extract the inner
   `opentsa-r36s-test.zip` straight into the handheld's Ports directory.
   `OpenTS-A.sh` and the `opentsa` directory should be beside each other.
3. Extract your Tiberian Sun game files into `opentsa/data`, with
   `TIBSUN.MIX` directly inside that directory. The package contains only
   the engine. Settings and saves go under `opentsa/user`.
4. Refresh Ports and launch **OpenTS-A**. Check that the menu appears. Move the
   cursor with the left stick and D-pad, use A for left click, B for right
   click and Start for Escape. On touchscreen devices, tap to click and drag
   to move while holding the click. Assign **Place Ready Building** to a face
   button under **Options > Controls** if wanted. Try starting a skirmish,
   then quit through the main menu and check that the frontend returns.
5. Keep `opentsa/opents.log` and `opents-r36s-check/check.log`. Record the
   last screen reached and whether the cursor, buttons, audio and exit worked.

## Adaptive fullscreen regression check

See `DISPLAY-TEST.md` for the 20261128-r1 test behavior and hardware checklist.
Build the asset-free presenter check with:

```sh
cmake -S platform/portmaster -B build/display-check
cmake --build build/display-check --target opents-display-test
SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software build/display-check/opents-display-test
```

The test covers late resizing, stale viewport/scale/clip recovery, aspect ratio,
letterbox clearing, drawing coverage, input edges, and a simulated 2x drawable.
It does not replace a test on ROCKNIX or an R36S.

For this snapshot, use Clang 18 or newer and libc++ 18 or newer, including the
development headers; libc++ 14 lacks the required `source_location` header.
The Display menu saves its independent setting in `user/display.cfg`. It does
not change the engine save-version stamp or rewrite existing saved games.

The configuration check needs no game data:

```sh
clang++ -std=c++20 -stdlib=libc++ -Icode tests/portmaster/display_settings_test.cpp code/portmaster_display.cpp -o /tmp/opents-display-settings-test
/tmp/opents-display-settings-test
```

When cross-building, use ARM64 libc/SDL link files and the libc++ runtime
shipped with the handheld package. Inspect `readelf --version-info` before
replacing the package engine; the new build must not raise its glibc baseline.

## Independent menu and cutscene scaling

See [UI-SCALING.md](UI-SCALING.md) for the 20261129-ui1 behavior and test checklist.
The internal game frame stays at the selected resolution. Presentation scopes
select a 640x480 menu region or the actual movie destination; a separate RGB565
texture presents that region without resizing gameplay surfaces. Pointer mapping
uses the same source/destination rectangles, and nested scopes restore the prior view.

Asset-free regression commands from the source root:

```sh
cc $(pkg-config --cflags sdl2) platform/portmaster/video.c platform/portmaster/ui_presentation_test.c $(pkg-config --libs sdl2) -lm -o /tmp/opents-ui-test
SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software /tmp/opents-ui-test
clang++ -std=c++20 -Icode/vqalib -fsyntax-only tests/portmaster/movie_buffer_sizing_test.cpp
```
