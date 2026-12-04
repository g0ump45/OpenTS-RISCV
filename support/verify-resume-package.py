"""Refuse absent, mismatched or failed movie-resume evidence."""
import json, subprocess, sys, tempfile
from pathlib import Path
r = Path(__file__).resolve().parents[1]
good = json.loads((r/'evidence/resume-loading/report.json').read_text())
with tempfile.TemporaryDirectory(dir=r/'.local', prefix='resume-gates-') as tmp:
    cases = [(None, 'Missing movie resume/loading-screen report'),
             (good | {'Game_sha256': '0'*64}, 'not a passing match'),
             (good | {'results': [{'status': 'FAIL'}]*5}, 'not a passing match')]
    for i, (report, message) in enumerate(cases):
        p = Path(tmp)/(str(i)+'.json')
        if report is not None: p.write_text(json.dumps(report))
        result = subprocess.run([sys.executable, str(r/'scripts/package-tester.py'),
                                 '--resume-report', str(p), '--name', 'refused-resume-test.zip'],
                                capture_output=True, text=True)
        assert result.returncode != 0 and message in result.stdout+result.stderr, (i, result.stdout, result.stderr)
print('PASS packaging refuses missing, mismatched and failing movie-resume reports')
