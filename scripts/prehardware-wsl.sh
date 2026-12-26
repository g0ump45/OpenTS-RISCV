#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
lab=${OPENTS_BATOCERA_LAB:-/opt/opents-riscv-20261130/batocera44}
data=${OPENTS_TEST_DATA_DIR:-/mnt/f/OpenTS-A Portmaster/data}
preview="$root/.local/prehardware-latest"
mkdir -p "$preview" "$lab"
finished=0
failure_report() {
    status=$?
    if [[ $finished == 0 ]]; then
        printf '<!doctype html><meta charset="utf-8"><h1>Pre-hardware setup blocked</h1><p>Setup or build failed with status %s. No build was sent. See console.log.</p><p><a href="console.log">Open log</a></p>\n' "$status" > "$preview/report.html"
        cp "$root/.local/lab-console.log" "$preview/console.log" 2>/dev/null || true
    fi
}
trap failure_report EXIT
printf '<!doctype html><meta charset="utf-8"><h1>Pre-hardware tests are running</h1><p>Return here when the command finishes.</p>\n' > "$preview/report.html"
exec > >(tee "$root/.local/lab-console.log") 2>&1
for tool in clang-18 cmake ninja mcopy unsquashfs qemu-riscv64-static python3 weston runuser; do
    command -v "$tool" >/dev/null || { echo "Missing tool: $tool. See PREHARDWARE.md for setup."; exit 2; }
done
python3 "$root/scripts/batocera-lab.py" prepare --lab "$lab"
python3 "$root/scripts/prepare-software-graphics.py" --lab "$lab" --sysroot /opt/opents-riscv-20261130/sysroot
bash "$root/scripts/build-prehardware.sh"
status=0
python3 "$root/scripts/run-prehardware.py" --lab "$lab" --build /opt/opents-riscv-parity-20261205/source/build-riscv64 --data "$data" || status=$?
latest=$(cat "$lab/latest-report.txt")
[[ -n "$latest" && -f "$latest" ]] || { echo 'This run did not produce a complete report; previous reports are not used.'; exit 1; }
cp -a "$(dirname -- "$latest")/." "$preview/"
mkdir -p "$root/evidence/prehardware"
cp "$preview/report.json" "$root/evidence/prehardware/report.json"
for logfile in "$preview/"*.log; do cp "$logfile" "$root/evidence/prehardware/"; done
if [[ $status == 0 ]]; then
    mkdir -p "$root/build-riscv64/bin"
    cp -a /opt/opents-riscv-parity-20261205/source/build-riscv64/bin/Game "$root/build-riscv64/bin/"
    riscv64-linux-gnu-readelf -h -A -d --version-info "$root/build-riscv64/bin/Game" > "$root/evidence/Game-elf.txt"
    python3 "$root/scripts/write-build-info.py"
fi
finished=1
echo "Local report: $preview/report.html"
echo "Automated gate exit status: $status. No build was sent or released."
exit "$status"
