#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
: "${OPENTS_RISCV_SYSROOT:?Set the build sysroot}"
: "${OPENTS_DATA_DIR:?Set a local game-data directory; it will only be read}"
session="$root/.local/qemu-skirmish"
mkdir -p "$session/user" "$root/evidence"
clang-18 --target=riscv64-linux-gnu --gcc-toolchain=/usr --sysroot="$OPENTS_RISCV_SYSROOT" \
    -march=rv64gc -mabi=lp64d -shared -fPIC -fuse-ld=lld \
    -I"$OPENTS_RISCV_SYSROOT/usr/include/SDL2" \
    "$root/tests/riscv-render-smoke.c" -lSDL2 -ldl -o "$session/render-smoke.so"
cat > "$session/user/SPAWN.INI" <<'EOF'
[Settings]
Scenario=G_CANYON.MAP
Name=Commander
Side=0
Color=4
AIPlayers=1
UnitCount=10
Seed=1729
Credits=5000
ShortGame=Yes
Bases=Yes
Protocol=0
EOF
cp "$session/user/SPAWN.INI" "$session/SPAWN.INI"
cd "$session"
status=0
SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software SDL_AUDIODRIVER=dummy \
    timeout -k 5 300 qemu-riscv64 -L "$OPENTS_RISCV_SYSROOT" \
    -E "LD_PRELOAD=$session/render-smoke.so" "$root/build-riscv64/bin/Game" \
    "-DATADIR=$OPENTS_DATA_DIR" "-USERDIR=$session/user" -SPAWN > "$root/evidence/qemu-engine.log" 2>&1 || status=$?
echo "QEMU_ENGINE_STATUS=$status" >> "$root/evidence/qemu-engine.log"
[[ $status == 0 ]]
grep -F 'SMOKE: presented 120 frames; quit queued=1' "$root/evidence/qemu-engine.log"
grep -F 'Game loop finished' "$root/evidence/qemu-engine.log"
