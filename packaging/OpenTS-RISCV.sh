#!/usr/bin/env bash
set -euo pipefail
port_dir=$(cd -- "$(dirname -- "$0")" && pwd)
game_dir="$port_dir/opents-riscv"
save_dir="${OPENTS_USER_DIR:-/userdata/saves/opents-riscv}"
export OPENTS_AUDIO_BACKEND="${OPENTS_AUDIO_BACKEND:-sdl}"
export OPENTS_AUDIO_LATENCY_MS="${OPENTS_AUDIO_LATENCY_MS:-256}"
mkdir -p "$save_dir/logs"
log="$save_dir/logs/startup-$(date +%Y%m%d-%H%M%S)-$$.log"
exec >"$log" 2>&1
trap 'status=$?; printf "Launcher exit status: %s\n" "$status"' EXIT
printf 'OpenTS-RISCV experimental startup %s\n' "$(date -Iseconds)"
printf 'Architecture: %s\n' "$(uname -m)"
getconf GNU_LIBC_VERSION || true
[[ ! -r /usr/share/batocera/batocera.version ]] || cat /usr/share/batocera/batocera.version
for variable in SDL_VIDEODRIVER SDL_RENDER_DRIVER SDL_AUDIODRIVER DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR OPENTS_LAYOUT OPENTS_AUDIO_BACKEND OPENTS_AUDIO_LATENCY_MS; do
    printf '%s=%s\n' "$variable" "${!variable-}"
done
if [[ $(uname -m) != riscv64 ]]; then
    echo 'This package requires riscv64 Linux.'; exit 2
fi
if [[ ${OPENTS_DIAGNOSTICS_ONLY:-0} == 1 ]]; then
    for tool in batocera-resolution; do
        command -v "$tool" >/dev/null && "$tool" currentResolution || true
    done
    [[ ! -r /proc/asound/cards ]] || cat /proc/asound/cards
    echo 'Diagnostics complete; engine not started.'; exit 0
fi
export OPENTS_USER_DIR="$save_dir"
export OPENTS_DATA_DIR="$game_dir/data"
if [[ -f "$game_dir/support/opents-platform.py" ]]; then
    if command -v python3 >/dev/null; then
        python3 "$game_dir/support/opents-platform.py" --apply-update "$port_dir" || {
            echo 'Setup/update is incomplete. Existing game files were kept; inspect this log.'; exit 5;
        }
    else
        echo 'Python 3 unavailable: online/setup features cannot run.'
    fi
fi
[[ -f "$game_dir/Game" ]] || { echo 'RISC-V Game binary missing; expected opents-riscv/Game beside this launcher.'; exit 3; }
if [[ ! -x "$game_dir/Game" ]]; then
    echo 'Restoring executable permission on bundled Game.'
    chmod u+x "$game_dir/Game" || { echo 'Cannot restore Game executable permission.'; exit 3; }
fi
[[ -x "$game_dir/Game" ]] || { echo 'Game is not executable; check filesystem mount permissions.'; exit 3; }
shopt -s nullglob nocaseglob
archives=("$game_dir"/data/[t]ibsun.mix)
(( ${#archives[@]} )) || { echo 'Place your Tiberian Sun data in opents-riscv/data with TIBSUN.MIX at its top level.'; exit 4; }
if [[ ! -e "$save_dir/display.cfg" ]]; then
    printf 'custom 1024 576\n' > "$save_dir/display.cfg"
    echo 'Created recommended display setting: 1024x576. Existing settings are preserved.'
fi
[[ ! -d "$game_dir/lib" ]] || export LD_LIBRARY_PATH="$game_dir/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
cd "$save_dir"
set +e
"$game_dir/Game" "-DATADIR=$game_dir/data" "-USERDIR=$save_dir" "$@"
status=$?
set -e
echo "Game exit status: $status"
exit "$status"
