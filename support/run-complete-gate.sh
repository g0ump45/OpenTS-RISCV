#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
rm -f -- .local/prehardware-latest/console.log evidence/prehardware/console.log
complete=0
finish() {
    status=$?
    if [[ $complete == 1 ]]; then
        printf '<h2>Supplemental checks: PASS</h2><p>Real minimap movies, radar restoration and both SDL fullscreen movie profiles passed for this build.</p>\n' >> .local/prehardware-latest/report.html
    elif [[ -f .local/prehardware-latest/report.html ]]; then
        printf '<h2>Complete gate: FAILED OR INCOMPLETE</h2><p>A main or supplemental check failed. Do not package this run.</p>\n' >> .local/prehardware-latest/report.html
    fi
    return "$status"
}
trap finish EXIT
# A fresh checkout has no ignored local binary for the packaging refusal tests.
bash ./scripts/build-prehardware.sh
mkdir -p build-riscv64/bin
cp /opt/opents-riscv-parity-20261205/source/build-riscv64/bin/Game build-riscv64/bin/Game
bash ./scripts/prehardware-wsl.sh
python3 ./support/verify-sidebar.py --label after-fix --stall
python3 ./support/verify-resume-loading.py
python3 ./support/verify-audio-cutscenes.py
python3 ./support/verify-parity.py
complete=1
