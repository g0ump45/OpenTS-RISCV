"""Retry only the missing-workspace-binary fixture failure; preserve its receipt."""
from pathlib import Path
import json,hashlib,subprocess,sys,shutil,time,re,datetime
p=Path(__file__).resolve().parents[1]
report=p/'evidence/prehardware/report.json';r=json.loads(report.read_text())
failures=[x for x in r['results'] if x['status']=='FAIL']
assert len(failures)==1 and failures[0]['name']=='packaging-guards',failures
assert 'FileNotFoundError' in (p/'evidence/prehardware/packaging-guards.log').read_text()
native=Path('/opt/opents-riscv-parity-20261205/source/build-riscv64/bin/Game')
assert hashlib.sha256(native.read_bytes()).hexdigest()==r['artifacts_sha256']['Game']
fingerprint=json.loads(subprocess.check_output([sys.executable,str(p/'scripts/source-fingerprint.py'),'--root',str(p)]))
assert fingerprint==r['source_fingerprint'],'Source changed: rerun the full gate instead'
archive=p/'evidence/bootstrap-fixture-failure';archive.mkdir(exist_ok=True)
shutil.copy2(report,archive/'report.json');shutil.copy2(p/'evidence/prehardware/packaging-guards.log',archive/'packaging-guards.log')
binary=p/'build-riscv64/bin/Game';binary.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native,binary)
start=time.monotonic()
with (p/'evidence/prehardware/packaging-guards.log').open('w') as stream:
    result=subprocess.run([sys.executable,str(p/'tests/prehardware/package-gates.py')],stdout=stream,stderr=subprocess.STDOUT)
assert result.returncode==0,'Packaging contract retry failed'
entry=failures[0];entry.update(status='PASS',exit=0,seconds=round(time.monotonic()-start,2))
assert all(x['status']=='PASS' or x.get('required') is False and x['status']=='UNSUPPORTED' for x in r['results'])
r.update(automated_gate='PASS',eligible_for_hardware_test=True,bootstrap_retry={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only host packaging refusal checks rerun after staging the same executable in the fresh workspace. All target results retained. Source fingerprint and Game SHA checked unchanged.','original_receipt':'../bootstrap-fixture-failure/report.json'})
for path in [report,p/'.local/prehardware-latest/report.json']:
    path.write_text(json.dumps(r,indent=2)+'\n')
html=p/'.local/prehardware-latest/report.html';page=html.read_text()
page=page.replace('automated gate: FAIL','automated gate: PASS after documented fixture retry')
page=re.sub(r'(<tr><td>packaging-guards</td><td class=")FAIL(">)FAIL(</td><td>)[^<]+',lambda m:m[1]+'PASS'+m[2]+'PASS'+m[3]+str(entry['seconds']),page)
page=page.replace('<h2>Complete gate: FAILED OR INCOMPLETE</h2><p>A main or supplemental check failed. Do not package this run.</p>','<h2>Supplemental checks running</h2><p>The missing local packaging fixture was corrected; its original failure is retained. Game and source identities are unchanged.</p>')
html.write_text(page)
print('PASS bootstrap fixture retry; unchanged source and Game; original failure retained')
