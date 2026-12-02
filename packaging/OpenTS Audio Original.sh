#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export OPENTS_AUDIO_BACKEND=miniaudio
export OPENTS_AUDIO_LATENCY_MS=256
exec bash ./OpenTS-RISCV.sh "$@"
