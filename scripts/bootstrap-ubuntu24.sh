#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$root/evidence" "$root/.local/apt/lists/partial" "$root/.local/apt/archives/partial" "$root/.local/sysroot"
apt-get update > "$root/evidence/host-apt-update.log" 2>&1
DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y clang-18 lld-18 libllvm18=1:18.1.3-1 libclang1-18=1:18.1.3-1 libclang-cpp18=1:18.1.3-1 gcc-riscv64-linux-gnu g++-riscv64-linux-gnu cmake ninja-build pkg-config qemu-user > "$root/evidence/host-tools-install.log" 2>&1
cat > "$root/.local/apt/sources.list" <<'EOF'
deb [arch=riscv64] https://ports.ubuntu.com/ubuntu-ports noble main universe
deb [arch=riscv64] https://ports.ubuntu.com/ubuntu-ports noble-updates main universe
deb [arch=riscv64] https://ports.ubuntu.com/ubuntu-ports noble-security main universe
EOF
touch "$root/.local/apt/status"
opts=(-o Acquire::IndexTargets::deb::CNF::DefaultEnabled=false -o Acquire::Languages=none -o APT::Sandbox::User=root -o "Dir::Etc::sourcelist=$root/.local/apt/sources.list" -o Dir::Etc::sourceparts=- -o "Dir::State::lists=$root/.local/apt/lists" -o "Dir::State::status=$root/.local/apt/status" -o "Dir::Cache::archives=$root/.local/apt/archives" -o APT::Architecture=riscv64 -o APT::Architectures::=riscv64)
apt-get "${opts[@]}" update > "$root/evidence/target-apt-update.log" 2>&1
apt-get "${opts[@]}" --download-only --no-install-recommends -y install libsdl2-dev libstdc++-13-dev > "$root/evidence/target-download.log" 2>&1
for package in "$root/.local/apt/archives/"*.deb; do
    dpkg-deb -x "$package" "$root/.local/sysroot"
done
echo RISCV_TOOLS_READY

[[ -e "$root/.local/sysroot/lib" ]] || ln -s usr/lib "$root/.local/sysroot/lib"
