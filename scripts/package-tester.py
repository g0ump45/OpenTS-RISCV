from pathlib import Path
import argparse,hashlib,json,subprocess,sys,zipfile

root = Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description='Package only a build with a matching green pre-hardware report.')
parser.add_argument('--report',type=Path,default=root/'evidence/prehardware/report.json')
parser.add_argument('--name',default='OpenTS-RISCV-experimental-20261130-prehardware.zip')
parser.add_argument('--sidebar-report',type=Path,default=root/'evidence/sidebar/after-fix/report.json')
parser.add_argument('--resume-report',type=Path,default=root/'evidence/resume-loading/report.json')
parser.add_argument('--parity-report',type=Path,default=root/'evidence/feature-parity/report.json')
args=parser.parse_args()
binary = root / 'build-riscv64/bin/Game'
if not binary.is_file():
    raise SystemExit('No built engine; refusing to label an incomplete package as playable')
raw = binary.read_bytes()
if not args.report.is_file(): raise SystemExit('Missing pre-hardware report; run the test lab first')
report=json.loads(args.report.read_text())
if report.get('automated_gate')!='PASS' or not report.get('eligible_for_hardware_test'):
    raise SystemExit('Pre-hardware gate is not green; refusing to package')
if report.get('artifacts_sha256',{}).get('Game')!=hashlib.sha256(raw).hexdigest():
    raise SystemExit('The report is for a different Game executable; refusing to package')
current=json.loads(subprocess.check_output([sys.executable,str(root/'scripts/source-fingerprint.py'),'--root',str(root)],text=True))
if current!=report.get('source_fingerprint'):
    raise SystemExit('Source changed after the tested build; rebuild and retest before packaging')
if not args.sidebar_report.is_file(): raise SystemExit('Missing sidebar integration report; refusing to package')
sidebar=json.loads(args.sidebar_report.read_text())
if sidebar.get('Game_sha256')!=hashlib.sha256(raw).hexdigest() or len(sidebar.get('results',[]))<3 or any(r.get('status')!='PASS' for r in sidebar['results']):
    raise SystemExit('Sidebar integration report is not a passing match for this Game; refusing to package')
if not args.resume_report.is_file():raise SystemExit('Missing movie resume/loading-screen report; refusing to package')
resume=json.loads(args.resume_report.read_text())
if resume.get('Game_sha256')!=hashlib.sha256(raw).hexdigest() or len(resume.get('results',[]))<5 or any(r.get('status')!='PASS' for r in resume['results']):
    raise SystemExit('Movie resume/loading-screen report is not a passing match for this Game; refusing to package')
if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 243:
    raise SystemExit('Expected a little-endian ELF64 RISC-V engine')
if not args.parity_report.is_file():raise SystemExit('Missing native feature-parity report; refusing to package')
parity=json.loads(args.parity_report.read_text())
if parity.get('Game_sha256')!=hashlib.sha256(raw).hexdigest() or len(parity.get('results',[]))<6 or any(r.get('status')!='PASS' and not (r.get('required') is False and r.get('status')=='UNSUPPORTED') for r in parity['results']):
    raise SystemExit('Native feature-parity report does not pass for this Game; refusing to package')
for name in ('opents-platform.py','opents_setup.py','setup-manifests.json'):
    if parity.get('helper_sha256',{}).get(name)!=hashlib.sha256((root/'packaging'/name).read_bytes()).hexdigest():raise SystemExit('Native helper changed after testing; refusing to package')
dist = root / 'dist'
dist.mkdir(exist_ok=True)
if Path(args.name).name != args.name or not args.name.endswith('.zip'): raise SystemExit('Expected a ZIP filename')
path = dist / args.name
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
    def add(source, target, executable=False):
        info = zipfile.ZipInfo(target)
        info.create_system = 3
        info.external_attr = (0o100755 if executable else 0o100644) << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, source.read_bytes())
    add(root/'packaging/OpenTS-RISCV.sh', 'OpenTS-RISCV.sh', True)
    for p in (root/'packaging').glob('OpenTS Audio *.sh'):
        add(p,p.name,True)
    if (root/'packaging/AUDIO-TEST.txt').is_file():
        add(root/'packaging/AUDIO-TEST.txt','AUDIO-TEST.txt')
    add(binary, 'opents-riscv/Game', True)
    for name in ('opents-platform.py','opents_setup.py','setup-manifests.json'):
        add(root/'packaging'/name,'opents-riscv/support/'+name)

    add(root/'TESTER.md', 'README.md')
    add(root/'evidence/BUILD-INFO.txt', 'opents-riscv/BUILD-INFO.txt')
    add(root/'provenance/riscv-source-manifest.json', 'opents-riscv/riscv-source-manifest.json')
    add(args.report,'opents-riscv/diagnostics/prehardware-report.json')
    add(args.sidebar_report,'opents-riscv/diagnostics/sidebar-report.json')
    add(args.resume_report,'opents-riscv/diagnostics/resume-loading-report.json')
    add(args.parity_report,'opents-riscv/diagnostics/feature-parity-report.json')
    for name in ('LICENSE.md','THIRD_PARTY_NOTICES.md'):
        add(root/name, 'opents-riscv/'+name)
    for p in (root/'thirdparty').rglob('*'):
        if p.is_file() and (p.name in {'LICENSE','COPYING'} or p.parent.name == 'licenses'):
            add(p, 'opents-riscv/licenses/'+p.relative_to(root/'thirdparty').as_posix())
    for name in ('Game-elf.txt','source-integrity.txt'):
        add(root/'evidence'/name,'opents-riscv/diagnostics/'+name)
    for p in (root/'evidence/prehardware').glob('*.log'):
        add(p,'opents-riscv/diagnostics/'+p.name)
    z.writestr('opents-riscv/data/PLACE_GAME_DATA_HERE.txt', 'Supply your own Tiberian Sun data. No game assets are included.\n')
(dist/'SHA256SUMS.txt').write_text(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n')
print(path)
