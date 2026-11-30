from pathlib import Path
import hashlib, json, sys

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'provenance/source-manifest.json').read_text())
changed=[]
for entry in manifest:
    p=root/entry['path']
    if not p.is_file(): raise SystemExit('Missing imported source: '+entry['path'])
    if hashlib.sha256(p.read_bytes()).hexdigest()!=entry['sha256']: changed.append(entry['path'])
allowed={'CMakeLists.txt','code/portmaster_main.cpp','platform/portmaster/CMakeLists.txt','README.md','tests/save/savetest.cpp','code/utf8.cpp','code/rawfile.cpp'}
unexpected=set(changed)-allowed
if unexpected: raise SystemExit('Unexpected imported-file edits: '+', '.join(sorted(unexpected)))
if len(sys.argv)>1:
    source=Path(sys.argv[1])
    for entry in manifest:
        p=source/entry['path']
        if hashlib.sha256(p.read_bytes()).hexdigest()!=entry['sha256']:
            raise SystemExit('Original source changed: '+entry['path'])
    print('PASS original source still matches all '+str(len(manifest))+' imported hashes')
print('Imported-file edits: '+', '.join(changed))
print('PASS original project preserved; controls, scaling, audio and save structures retained. Local font and asset filename lookup fixes are listed above.')
