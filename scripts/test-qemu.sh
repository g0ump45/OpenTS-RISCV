#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
: "${OPENTS_RISCV_SYSROOT:?Set the same sysroot used to build}"
mkdir -p "$root/evidence"
for name in opents-display-test opents-ui-presentation-test opents-riscv-portability-test; do
    SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software SDL_AUDIODRIVER=dummy \
      timeout -k 5 120 qemu-riscv64 -L "$OPENTS_RISCV_SYSROOT" \
      "$root/build-riscv64/portmaster/$name" > "$root/evidence/qemu-$name.log" 2>&1
done
echo 'QEMU SDL presentation tests passed. Physical drivers and controls still require hardware.'
