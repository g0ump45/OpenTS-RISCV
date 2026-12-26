#!/usr/bin/env python3
"""Copy by content and give changed inputs a fresh build timestamp."""
from pathlib import Path
import os, shutil, sys
source=Path(sys.argv[1]).resolve();target=Path(sys.argv[2]).resolve()
if str(target)!='/opt/opents-riscv-parity-20261205/source':raise SystemExit('Unexpected isolated build destination')
for item in ['CMakeLists.txt','LICENSE.md','THIRD_PARTY_NOTICES.md','cmake','code','platform','thirdparty','scripts','tests','packaging']:
    src=source/item;dst=target/item
    files=[src] if src.is_file() else [p for p in src.rglob('*') if p.is_file() and '__pycache__' not in p.parts and not p.is_symlink()]
    names=set()
    for file in files:
        dest=target/file.relative_to(source);names.add(dest)
        if not dest.exists() or file.read_bytes()!=dest.read_bytes():
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest);os.utime(dest,None)
    if src.is_dir() and dst.exists():
        for old in dst.rglob('*'):
            if old.is_file() and old not in names:old.unlink()
