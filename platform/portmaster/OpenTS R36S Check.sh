#!/bin/bash
set -e

port_dir=$(cd -- "$(dirname -- "$0")" && pwd)
check_dir="$port_dir/opents-r36s-check"
mkdir -p "$check_dir"
exec >"$check_dir/check.log" 2>&1

printf '%s\n' 'OpenTS handheld check'
uname -m
bits=$(getconf LONG_BIT 2>/dev/null || true)
printf 'User-space bits: %s\n' "${bits:-unknown}"
getconf GNU_LIBC_VERSION 2>/dev/null || true
if [ -r /etc/os-release ]; then cat /etc/os-release; fi
if [ -r /proc/device-tree/compatible ]; then
    tr '\0' '\n' </proc/device-tree/compatible
fi

case "$(uname -m):$bits" in
    aarch64:64) abi=aarch64 ;;
    aarch64:32|armv*:32) abi=armhf ;;
    *) printf '%s\n' 'No matching ARM build.'; exit 1 ;;
esac

for candidate in /opt/system/Tools/PortMaster /opt/tools/PortMaster \
                 "$XDG_DATA_HOME/PortMaster" "$port_dir/PortMaster" \
                 /roms/ports/PortMaster /roms2/ports/PortMaster; do
    if [ -r "$candidate/control.txt" ]; then
        controlfolder="$candidate"
        # PortMaster helpers may read unset variables or return nonzero.
        set +e
        source "$controlfolder/control.txt"
        if [ -r "$controlfolder/mod_$CFW_NAME.txt" ]; then
            source "$controlfolder/mod_$CFW_NAME.txt"
        fi
        if declare -F get_controls >/dev/null; then get_controls; fi
        set -e
        break
    fi
done

probe="$check_dir/probe.$abi"
if [ ! -x "$probe" ]; then
    printf 'Missing executable: %s\n' "$probe"
    exit 1
fi
cd "$check_dir"
exec "$probe"
