#!/bin/bash
set -e

port_dir=$(cd -- "$(dirname -- "$0")" && pwd)
game_dir="$port_dir/opentsa"
cd "$game_dir"
[[ ! -f "$game_dir/opents.log" ]] || mv -f "$game_dir/opents.log" "$game_dir/opents.previous.log"
exec >"$game_dir/opents.log" 2>&1
trap 'printf "Launcher failed at line %s (status %s)\n" "$LINENO" "$?"' ERR
printf 'OpenTS display-test 20261129-ui1: %s\n' "$(date -Iseconds)"
uname -a
cat /etc/os-release 2>/dev/null || true
for variable in SDL_VIDEODRIVER SDL_RENDER_DRIVER SDL_VIDEO_FULLSCREEN_DISPLAY DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR XDG_SESSION_TYPE OPENTS_LAYOUT; do
    printf '%s=%s\n' "$variable" "${!variable-}"
done

if [[ -z ${SDL_VIDEODRIVER:-} && -n ${WAYLAND_DISPLAY:-} ]]; then
    wayland_socket="${WAYLAND_DISPLAY}"
    [[ "$wayland_socket" = /* ]] || wayland_socket="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/$wayland_socket"
    if [[ -S "$wayland_socket" ]] && grep -qi rocknix /etc/os-release 2>/dev/null; then
        export SDL_VIDEODRIVER=wayland
        export OPENTS_AUTO_VIDEO=1
        printf '%s\n' 'Using the active ROCKNIX Wayland session (X11 initialization fallback allowed).'
    fi
fi

machine=$(uname -m)
bits=$(getconf LONG_BIT 2>/dev/null || true)
printf 'OpenTS-A handheld engine: %s, %s-bit user space\n' "$machine" "${bits:-unknown}"
getconf GNU_LIBC_VERSION 2>/dev/null || true

if [[ "$machine:$bits" != aarch64:64 ]]; then
    printf '%s\n' 'This test build requires 64-bit ARM user space.'
    exit 1
fi

if [[ -f "$game_dir/Game" && ! -x "$game_dir/Game" ]]; then
    chmod +x "$game_dir/Game" || true
fi
if [[ ! -x "$game_dir/Game" ]]; then
    printf '%s\n' 'The Game executable is missing or lacks execute permission.'
    exit 1
fi

shopt -s nullglob nocaseglob
archives=("$game_dir"/data/[t]ibsun.mix)
if (( ${#archives[@]} == 0 )) || [[ ! -r "${archives[0]}" ]]; then
    printf '%s\n' 'Extract your Tiberian Sun files into opentsa/data, with TIBSUN.MIX directly inside it.'
    exit 1
fi

mkdir -p "$game_dir/user"
export LD_LIBRARY_PATH="$game_dir/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
printf 'Starting Game: backend=%s layout=%s\n' "${SDL_VIDEODRIVER:-automatic}" "${OPENTS_LAYOUT:-adaptive}"
trap - ERR
set +e
"$game_dir/Game" "-DATADIR=$game_dir/data" "-USERDIR=$game_dir/user"
status=$?
printf 'Game exited with status %s\n' "$status"
exit "$status"
