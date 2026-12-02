from pathlib import Path
import hashlib,json,re

root=Path(__file__).resolve().parents[1]
excluded={'.local','.git','dist','build-riscv64','build-native','evidence','provenance','__pycache__'}
entries=[]
for p in sorted(root.rglob('*')):
    rel=p.relative_to(root)
    if not p.is_file() or any(part in excluded for part in rel.parts): continue
    entries.append({'path':rel.as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
manifest=json.dumps(entries,indent=2)+'\n'
(root/'provenance/riscv-source-manifest.json').write_text(manifest,newline='\n')
binary=root/'build-riscv64/bin/Game'
elf=(root/'evidence/Game-elf.txt').read_text()
def highest(prefix):
    versions=set(re.findall(re.escape(prefix)+r'([0-9]+(?:\.[0-9]+)+)',elf))
    return max(versions,key=lambda s:tuple(map(int,s.split('.')))) if versions else 'none found'
text='\n'.join([
    'OpenTS-RISCV private experimental audio comparison build 20261202',
    'Target: riscv64 Linux RV64GC / LP64D; VisionFive 2 / JH7110 hardware validation pending',
    'Compiler: Clang 18.1.3, GCC 13 cross C++ library, Ubuntu 24.04 RISC-V development sysroot',
    'Engine save/version stamp: 0.2.0',
    'Game SHA256: '+hashlib.sha256(binary.read_bytes()).hexdigest(),
    'RISC-V source manifest SHA256: '+hashlib.sha256(manifest.encode()).hexdigest(),
    'Highest required GLIBC: '+highest('GLIBC_'),
    'Highest required GLIBCXX: '+highest('GLIBCXX_'),
    'No game data, user saves or credentials included.',
    'Tester target: Batocera v44 stable JH7110 image dated 2026-11-22; see prehardware report for runtime and software-GPU scope.',
    'QEMU tests use software rendering and do not verify physical GPU, audio or controllers.',
])+'\n'
(root/'evidence/BUILD-INFO.txt').write_text(text,newline='\n')
print(text)
