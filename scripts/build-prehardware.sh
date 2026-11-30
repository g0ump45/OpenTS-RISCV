#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
native=/opt/opents-riscv-20261130/source
mkdir -p "$native"
for item in CMakeLists.txt LICENSE.md THIRD_PARTY_NOTICES.md cmake code platform thirdparty scripts tests packaging; do
    cp -a "$root/$item" "$native/"
done
export OPENTS_RISCV_SYSROOT=/opt/opents-riscv-20261130/sysroot
cmake -S "$native" -B "$native/build-riscv64" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$native/cmake/toolchains/riscv64-linux-clang.cmake" \
    -DOPENTS_RISCV_SYSROOT="$OPENTS_RISCV_SYSROOT" \
    -DCMAKE_BUILD_TYPE=Release -DOPENTS_PORTMASTER=ON -DOPENTS_PREHARDWARE_TESTS=ON -DCMAKE_SKIP_RPATH=ON
cmake --build "$native/build-riscv64" --target OpenTS opents-prehardware-tests \
    opents-display-test opents-ui-presentation-test opents-riscv-portability-test --parallel "${JOBS:-4}"
for pair in 'riscv-render-smoke.c render-smoke.so' 'prehardware/ui-smoke.c ui-smoke.so' 'prehardware/movie-smoke.c movie-smoke.so'; do
    read -r input output <<< "$pair"
    clang-18 --target=riscv64-linux-gnu --gcc-toolchain=/usr --sysroot="$OPENTS_RISCV_SYSROOT" \
        -march=rv64gc -mabi=lp64d -shared -fPIC -fuse-ld=lld \
        -I"$OPENTS_RISCV_SYSROOT/usr/include/SDL2" \
        "$native/tests/$input" -lSDL2 -ldl -o "$native/build-riscv64/lab-bin/$output"
done
python3 "$native/scripts/source-fingerprint.py" --root "$native" --output "$native/build-riscv64/source-fingerprint.json"
