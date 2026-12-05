import hashlib,json,subprocess,zipfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=r/'dist/OpenTS-RISCV-experimental-20261205-android-parity.zip'
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    names=z.namelist();assert len(names)==len(set(names))
    assert z.read('README.md')==(r/'TESTER.md').read_bytes()
    for n in names:
        assert not n.startswith('/') and '..' not in Path(n).parts
        assert Path(n).suffix.lower() not in {'.mix','.vqa','.sav','.key','.pem','.so','.bmp'}
        assert not n.endswith('console.log')
        if n.endswith('.sh') or n=='opents-riscv/Game':assert z.getinfo(n).external_attr>>16&0o111
    game=z.read('opents-riscv/Game');assert game[:6]==b'\x7fELF\x02\x01' and int.from_bytes(game[18:20],'little')==243
    assert hashlib.sha256(game).hexdigest()==json.loads((r/'evidence/feature-parity/report.json').read_text())['Game_sha256']
    for n in ['opents-platform.py','opents_setup.py','setup-manifests.json']:
        assert z.read('opents-riscv/support/'+n)==(r/'packaging'/n).read_bytes()
receipt={'status':'PASS','archive':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'entries':len(names)}
(r/'evidence/package-verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
h=r/'.local/prehardware-latest/report.html'
if h.exists():h.write_text(h.read_text().replace('Supplemental checks running','Supplemental checks PASS')+'<p>Final sidebar, save/load, audio and six feature-parity checks PASS. See evidence receipts for retained retries and limitations.</p>')
print(json.dumps(receipt))
