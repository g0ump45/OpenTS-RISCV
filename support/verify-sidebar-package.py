"""Check refusal of an absent, mismatched or failing sidebar proof."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
good=json.loads((r/'evidence/sidebar/after-fix/report.json').read_text())
with tempfile.TemporaryDirectory(dir=r/'.local',prefix='sidebar-gates-') as tmp:
    root=Path(tmp)
    cases=[(None,'Missing sidebar integration report'),
           (good|{'Game_sha256':'0'*64},'not a passing match'),
           (good|{'results':[{'status':'FAIL'}]*3},'not a passing match')]
    for i,(report,message) in enumerate(cases):
        p=root/(str(i)+'.json')
        if report is not None:p.write_text(json.dumps(report))
        result=subprocess.run([sys.executable,str(r/'scripts/package-tester.py'),'--sidebar-report',str(p),'--name','refused-sidebar-test.zip'],capture_output=True,text=True)
        assert result.returncode!=0 and message in result.stdout+result.stderr,(i,result.stdout,result.stderr)
print('PASS packaging refuses missing, mismatched and failing sidebar integration reports')
