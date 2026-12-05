"""Reproducible three-way import; never modifies the Android source."""
from pathlib import Path
import subprocess, tempfile, json
root=Path(__file__).resolve().parents[1]
android=root.parent.parent/'OpenTS-A'
base='fe6e449'
head='f8ca22e'
skip={'android_options.cpp','android_main.cpp','android_video.cpp','android_video.h','android_controls.cpp','android_controls.h','CMakeLists.txt','android_cursor.cpp','android_cursor.h','android_pointer_layout.h','android_hardware_input.h','android_relay.cpp'}
paths=subprocess.check_output(['git','-C',str(android),'diff','--name-only',base,head,'--','code'],text=True).splitlines()
conflicts=[]
with tempfile.TemporaryDirectory(dir=root/'.local') as tmp:
    for name in paths:
        if Path(name).name in skip:continue
        p=root/name
        theirs=(android/name).read_bytes().replace(b'\r\n',b'\n')
        prior=subprocess.run(['git','-C',str(android),'show',base+':'+name],capture_output=True)
        if not p.exists() or prior.returncode:
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(theirs);continue
        files=[Path(tmp)/str(i) for i in range(3)]
        for f,data in zip(files,[p.read_bytes().replace(b'\r\n',b'\n'),prior.stdout.replace(b'\r\n',b'\n'),theirs]):f.write_bytes(data)
        result=subprocess.run(['git','merge-file','-p','-L','RISCV','-L',base,'-L','Android',*[str(f) for f in files]],capture_output=True)
        p.write_bytes(result.stdout)
        if result.returncode:conflicts.append(name)
print(json.dumps({'source':head,'files':len(paths),'conflicts':conflicts},indent=2))
