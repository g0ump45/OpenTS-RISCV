"""Summarise an OpenTS-RISCV startup log locally; never upload or rewrite it."""
import argparse
import json
import re
from pathlib import Path


def analyze(text):
    # A previous failed launch must not contaminate the most recent session.
    sessions = re.split(r'(?m)^OpenTS-RISCV experimental startup ', text)
    text = ('OpenTS-RISCV experimental startup ' + sessions[-1]) if len(sessions) > 1 else text
    facts = {}
    patterns = {
        'architecture': r'(?m)^Architecture:\s*([\w-]+)',
        'glibc': r'(?m)^glibc\s+([\d.]+)',
        'batocera': r'(?m)^(\d{2})\s+20\d{2}/\d{2}/\d{2}',
        'sdl': r'\bSDL=([\d.]+)',
        'video_driver': r'OpenTS display-test[^\n]*\bdriver=([\w-]+)',
        'renderer': r'\brenderer=([\w-]+)',
        'fault_pc': r'fault PC\s+(0x[0-9a-fA-F]+)',
    }
    for name, pattern in patterns.items():
        found = re.findall(pattern, text)
        if found:
            facts[name] = found[-1]
    for label, pattern in [('launcher_exit', r'Launcher exit status:\s*(-?\d+)'), ('game_exit', r'Game exit status:\s*(-?\d+)'), ('qemu_exit', r'QEMU_ENGINE_STATUS=(-?\d+)')]:
        found = re.findall(pattern, text)
        if found:
            facts[label] = int(found[-1])
    facts['game_loop_finished'] = 'Game loop finished' in text
    facts['emulation_markers'] = bool(re.search(r'QEMU_ENGINE_STATUS|SMOKE:|LAB_UI_', text))
    findings = []

    def add(code, severity, message, next_step):
        findings.append(dict(code=code, severity=severity, message=message, next_step=next_step))

    if facts.get('architecture') not in (None, 'riscv64') or re.search(r'requires riscv64|Exec format error', text, re.I):
        add('architecture', 'error', 'This is not a compatible RISC-V launch.', 'Confirm the device/image is riscv64 and use the RISC-V package.')
    if re.search(r'Game binary missing|Game is not executable|Cannot restore Game executable permission|Permission denied', text, re.I):
        add('engine_permission', 'error', 'The executable is missing or could not be executed.', 'Check that opents-riscv/Game exists and that it and the launcher are executable.')
    if re.search(r'Place your Tiberian Sun data|with TIBSUN.MIX at its top level', text, re.I):
        add('game_data', 'error', 'The launcher did not find the required game data.', 'Put TIBSUN.MIX directly inside opents-riscv/data, alongside the other game files.')
    if re.search(r'error while loading shared libraries', text, re.I):
        add('library', 'error', 'The system loader could not load a required library.', 'Return the original log so the named dependency can be checked against the installed image.')
    missing_versions = sorted(set(re.findall(r"version\s+[`'\"]?(GLIBC(?:XX)?_[\d.]+)['\"]?\s+not found", text)))
    if missing_versions:
        facts['missing_runtime_versions'] = missing_versions
        add('runtime_version', 'error', 'The installed runtime does not provide required library versions.', 'Check the installed Batocera version; rebuild against its matching SDK rather than replacing system libc.')
    renderer_started = bool(re.search(r'OpenTS renderer=\S+', text))
    if re.search(r'SDL video initialization failed|SDL X11 initialization failed|Unable to initialize OpenTS-A drawing surfaces', text, re.I):
        add('video', 'warning' if renderer_started else 'error', 'Video initialization needed a fallback.' if renderer_started else 'Video initialization failed.', 'Return the original log with the display connection and resolution details.')
    if re.search(r'MESA-LOADER: failed to open|failed.*(?:libEGL|libGLES)|EGL_NOT_INITIALIZED', text, re.I):
        add('graphics_driver', 'warning', 'The graphics stack reported a driver-loading or EGL problem.', 'Check the original graphics messages; the PC software-rendering results do not establish the board driver is working.')
    if re.search(r'Unable to read scenario|Scenario ini load failed|Load_Scenario_File[^\n]*not available', text, re.I):
        add('scenario', 'error', 'The requested map could not be loaded, even if the process returned zero.', 'Check the complete game-data set and archive filenames; return the original log.')
    if re.search(r'Sidebar movie[^\n]*stopped after 8 seconds', text):
        add('sidebar_stall', 'error', 'A minimap movie stalled and the recovery guard ended it.', 'Return the startup log and identify the mission and transmission; radar restoration alone does not mean the clip played correctly.')
    if re.search(r'Sidebar restore: (?:cannot open|invalid frame)|Sidebar seek failed|Load: invalid sidebar movie',text):
        add('movie_resume','error','A saved minimap movie could not be restored.','Return the startup log and say whether this save was created with the new build; keep the original save unchanged.')
    if re.search(r'Audio: no output device|sound disabled|Audio: stream did not stop in time', text, re.I):
        add('audio', 'warning', 'The audio device or stream reported a problem.', 'Ask whether sound was audible and whether it stopped or lagged; include the original log.')
    if re.search(r'SDL audio (?:init|open) failed|SDL audio: invalid latency', text, re.I):
        add('sdl_audio', 'error', 'The selected SDL audio profile could not open its output.', 'Return this startup log and compare the Original profile; do not treat silence as successful audio playback.')
    facts['audio_disabled_for_comparison'] = 'Audio: explicitly disabled for comparison' in text
    if re.search(r'Error loading game|Unable to (?:save|load) game', text, re.I) or (re.search(r'LOADING GAME|Saving Map', text) and re.search(r'\*{3,}\s*FAILED!', text)):
        add('save_load', 'error', 'A save/load operation reported failure.', 'Keep the save unchanged and return the log; do not overwrite the original save while investigating.')
    signals = re.findall(r'fatal signal\s+(\d+)', text, re.I)
    if signals:
        facts['fatal_signal'] = int(signals[-1])
        add('crash', 'error', 'The engine reported a fatal signal.', 'Return the original log and describe the last action before the crash.')
    exits = [facts[k] for k in ('launcher_exit', 'game_exit', 'qemu_exit') if k in facts]
    if 124 in exits:
        add('timeout', 'error', 'The bounded emulation test timed out.', 'Check its last progress marker; a timeout is not a clean exit or proof of a hardware failure.')
    elif any(code != 0 for code in exits):
        add('exit', 'error', 'The launch ended with a nonzero status.', 'Use the earlier error messages in the original log to identify the cause.')
    diagnostics = 'Diagnostics complete; engine not started.' in text
    if any(f['severity'] == 'error' for f in findings):
        status = 'FAILED'
    elif diagnostics:
        status = 'DIAGNOSTICS ONLY'
    elif exits and all(code == 0 for code in exits):
        status = 'COMPLETED WITH WARNINGS' if findings else 'COMPLETED'
    else:
        status = 'INCOMPLETE LOG'
    return dict(status=status, facts=facts, findings=findings, interpretation='A completed process does not prove that graphics, controls, sound or save compatibility worked. Confirm those with the tester.', privacy='Only recognised technical facts and fixed diagnostic messages are included; raw log lines are not copied into this summary.')


def render(report):
    lines = ['OpenTS-RISCV tester log summary', '', 'Result: ' + report['status'], '']
    lines += [f'{key.replace("_", " ")}: {value}' for key, value in report['facts'].items()]
    for item in report['findings']:
        lines += ['', item['severity'].upper() + ': ' + item['message'], 'Next: ' + item['next_step']]
    lines += ['', report['interpretation'], '', report['privacy'], '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    raw = args.log.read_bytes()
    report = analyze(raw.decode('utf-8', errors='replace'))
    result = json.dumps(report, indent=2) + '\n' if args.json else render(report)
    if args.output:
        if args.output.resolve() == args.log.resolve():
            parser.error('The summary output must be a different file from the original log')
        args.output.write_text(result, encoding='utf-8')
    else:
        print(result, end='')


if __name__ == '__main__':
    main()
