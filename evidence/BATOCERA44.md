# Batocera v44 target confirmation — 30 November 2026

The user confirmed that the VisionFive 2 tester runs **Batocera v44 stable**. This supersedes the initial report's statement that the tester's version was unknown. Keep OpenTS-RISCV experimental and private.

Batocera's official image table lists a stable v44 JH7110 / VisionFive 2 v1.3B image dated 2026-11-22: https://www.batocera.org/download/table

The existing tested executable and ZIP are unchanged. Their requirements remain GLIBC 2.38, GLIBCXX 3.4.31 and SDL2. The release number and image listing alone do not verify the installed image's library symbol versions, display backend or physical device behavior. Exact runtime compatibility has not yet been established; no v44-specific SDK rebuild or hardware test was performed for this update.

Next evidence: run the existing experimental launcher on the tester's v44 installation and return its startup log from /userdata/saves/opents-riscv/logs/. The launcher already records the installed Batocera version, libc version, selected display/audio environment and loader/engine errors. Test menus, cutscenes, skirmish, controller behavior, audio and save/reload. If a library/loader mismatch appears, use the matching v44 JH7110 SDK for the next build.

The initial ZIP's build information remains a historical record of its original creation. This target confirmation does not imply that hardware testing has passed or authorize a public release.
