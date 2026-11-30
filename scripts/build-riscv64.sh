#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
: "${OPENTS_RISCV_SYSROOT:?Set this to the RISC-V SDK/sysroot}"
export OPENTS_RISCV_SYSROOT
mkdir -p "$root/evidence"
cmake --fresh -S "$root" -B "$root/build-riscv64" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$root/cmake/toolchains/riscv64-linux-clang.cmake" \
  -DOPENTS_RISCV_SYSROOT="$OPENTS_RISCV_SYSROOT" \
  -DCMAKE_BUILD_TYPE=Release -DOPENTS_PORTMASTER=ON -DCMAKE_SKIP_RPATH=ON \
  2>&1 | tee "$root/evidence/configure-riscv64.log"
cmake --build "$root/build-riscv64" --target OpenTS opents-handheld-check opents-display-test opents-ui-presentation-test opents-riscv-portability-test --parallel "${JOBS:-4}" \
  2>&1 | tee "$root/evidence/build-riscv64.log"
riscv64-linux-gnu-readelf -h -A -d --version-info "$root/build-riscv64/bin/Game" > "$root/evidence/Game-elf.txt"
