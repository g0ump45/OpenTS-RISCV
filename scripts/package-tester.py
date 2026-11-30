from pathlib import Path
import hashlib, shutil, zipfile

root = Path(__file__).resolve().parents[1]
binary = root / 'build-riscv64/bin/Game'
if not binary.is_file():
    raise SystemExit('No built engine; refusing to label an incomplete package as playable')
raw = binary.read_bytes()
if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 243:
    raise SystemExit('Expected a little-endian ELF64 RISC-V engine')
dist = root / 'dist'
dist.mkdir(exist_ok=True)
path = dist / 'OpenTS-RISCV-experimental-20261130.zip'
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
    def add(source, target, executable=False):
        info = zipfile.ZipInfo(target)
        info.create_system = 3
        info.external_attr = (0o100755 if executable else 0o100644) << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, source.read_bytes())
    add(root/'packaging/OpenTS-RISCV.sh', 'OpenTS-RISCV.sh', True)
    add(binary, 'opents-riscv/Game', True)
    add(root/'TESTER.md', 'README.md')
    add(root/'evidence/BUILD-INFO.txt', 'opents-riscv/BUILD-INFO.txt')
    add(root/'provenance/riscv-source-manifest.json', 'opents-riscv/riscv-source-manifest.json')
    for name in ('LICENSE.md','THIRD_PARTY_NOTICES.md'):
        add(root/name, 'opents-riscv/'+name)
    for p in (root/'thirdparty').rglob('*'):
        if p.is_file() and (p.name in {'LICENSE','COPYING'} or p.parent.name == 'licenses'):
            add(p, 'opents-riscv/licenses/'+p.relative_to(root/'thirdparty').as_posix())
    for p in (root/'evidence').glob('*'):
        if p.is_file() and (p.suffix == '.txt' or p.name.startswith('qemu-')):
            add(p, 'opents-riscv/diagnostics/'+p.name)
    z.writestr('opents-riscv/data/PLACE_GAME_DATA_HERE.txt', 'Supply your own Tiberian Sun data. No game assets are included.\n')
(dist/'SHA256SUMS.txt').write_text(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n')
print(path)
