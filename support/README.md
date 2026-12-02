# Tester-log checker

Drag a returned startup log onto **Analyze Tester Log.cmd** on this PC. A readable `.summary.txt` is created beside the original log and opened. Python is the only dependency. The original file is read only; nothing is uploaded.

The summary identifies missing data/executable permissions, incompatible architecture, missing runtime libraries, video initialization, audio warnings, map-load failures, crashes and incomplete exits. A zero exit with a map-load error is still a failure. Diagnostics-only and emulator runs are identified separately. Recognised technical facts are extracted; raw lines, account details and arbitrary paths are not copied to the summary.

This is triage, not a diagnosis of every possible hardware fault. A clean exit does not establish correct graphics, controller mappings or sound. Keep the original log for investigation, and review it before sharing.

Command line: `python support/analyze_tester_log.py startup.log`. Add `--json` for structured output or `--output summary.txt` to save it. Run its tests with `python -m unittest discover -s support -p "test_*.py"`.

These support tools are separate from the frozen tested executable and do not alter or repackage it.
