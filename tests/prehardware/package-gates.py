from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
root=Path(__file__).resolve().parents[2]
binary=root/'build-riscv64/bin/Game'
game_sha=hashlib.sha256(binary.read_bytes()).hexdigest()
fixtures=[
    ({'automated_gate':'FAIL','eligible_for_hardware_test':False},'Pre-hardware gate is not green'),
    ({'automated_gate':'PASS','eligible_for_hardware_test':True,'artifacts_sha256':{'Game':'0'*64}},'different Game executable'),
    ({'automated_gate':'PASS','eligible_for_hardware_test':True,'artifacts_sha256':{'Game':game_sha},'source_fingerprint':{'sha256':'0'*64}},'Source changed after the tested build'),
]
with tempfile.TemporaryDirectory(prefix='package-guards-',dir=root/'.local') as tmp:
    for i,(report,message) in enumerate(fixtures):
        p=Path(tmp)/f'{i}.json'; p.write_text(json.dumps(report))
        result=subprocess.run([sys.executable,str(root/'scripts/package-tester.py'),'--report',str(p)],capture_output=True,text=True,timeout=45)
        assert result.returncode!=0 and message in result.stdout+result.stderr,(i,result.returncode,result.stdout,result.stderr)
print('PASS packaging refuses failed gates, a different executable and source changes after testing')
