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
bash ./scripts/prehardware-wsl.sh
python3 ./support/verify-sidebar.py --label after-fix --stall
python3 ./support/verify-resume-loading.py
python3 ./support/verify-audio-cutscenes.py
complete=1
