"""Refuse absent, mismatched, failed or changed-helper parity evidence."""
import copy,json,subprocess,sys,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
good=json.loads((r/'evidence/feature-parity/report.json').read_text())
wrong_helper=copy.deepcopy(good);wrong_helper['helper_sha256']['opents-platform.py']='0'*64
with tempfile.TemporaryDirectory(dir=r/'.local',prefix='parity-package-gates-') as tmp:
    cases=[(None,'Missing native feature-parity report'),
           (good|{'Game_sha256':'0'*64},'does not pass'),
           (good|{'results':[{'status':'FAIL','required':True}]*6},'does not pass'),
           (wrong_helper,'Native helper changed after testing')]
    for i,(report,message) in enumerate(cases):
        p=Path(tmp)/(str(i)+'.json')
        if report is not None:p.write_text(json.dumps(report))
        result=subprocess.run([sys.executable,str(r/'scripts/package-tester.py'),'--parity-report',str(p),'--name','refused-parity-test.zip'],capture_output=True,text=True)
        assert result.returncode and message in result.stdout+result.stderr,(i,result.stdout,result.stderr)
print('PASS packaging refuses missing/wrong/failed parity receipts and changed native helpers')
