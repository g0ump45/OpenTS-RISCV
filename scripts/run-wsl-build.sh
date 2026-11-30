#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
native=/opt/opents-riscv-20261130
mkdir -p "$native/source" "$root/evidence" "$root/build-riscv64/bin" "$root/build-riscv64/portmaster"
test -e "$native/sysroot" || ln -s "$root/.local/sysroot" "$native/sysroot"
for item in CMakeLists.txt LICENSE.md THIRD_PARTY_NOTICES.md cmake code platform thirdparty scripts tests; do
    cp -a "$root/$item" "$native/source/"
done
collect() {
    cp -a "$native/source/evidence/." "$root/evidence/" 2>/dev/null || true
    cp -a "$native/source/build-riscv64/bin/Game" "$root/build-riscv64/bin/" 2>/dev/null || true
    for name in opents-handheld-check opents-display-test opents-ui-presentation-test opents-riscv-portability-test; do
        cp -a "$native/source/build-riscv64/portmaster/$name" "$root/build-riscv64/portmaster/" 2>/dev/null || true
    done
}
trap collect EXIT
export OPENTS_RISCV_SYSROOT="$native/sysroot"
bash "$native/source/scripts/build-riscv64.sh"
bash "$native/source/scripts/test-qemu.sh"
