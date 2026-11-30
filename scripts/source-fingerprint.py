#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser()
p.add_argument('--root',required=True)
p.add_argument('--output')
a=p.parse_args(); root=Path(a.root).resolve()
files=[root/'CMakeLists.txt']
for name in ['code','cmake','platform','thirdparty','tests','scripts','packaging']:
    files.extend(path for path in (root/name).rglob('*') if path.is_file() and not path.is_symlink() and '__pycache__' not in path.parts)
entries=[{'path':path.relative_to(root).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for path in sorted(files,key=lambda path:path.relative_to(root).as_posix())]
payload=json.dumps(entries,sort_keys=True,separators=(',',':'))
receipt={'sha256':hashlib.sha256(payload.encode()).hexdigest(),'files':len(entries)}
text=json.dumps(receipt,sort_keys=True)+'\n'
if a.output: Path(a.output).write_text(text)
else: print(text,end='')
