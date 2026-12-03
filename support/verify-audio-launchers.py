"""Host Bash checks for comparison launchers and extraction permission repair."""
from pathlib import Path
import os, shutil, subprocess, tempfile

packaging=Path(__file__).resolve().parents[1]/'packaging'
with tempfile.TemporaryDirectory(prefix='audio launchers with spaces ') as directory:
    root=Path(directory)
    stub=root/'OpenTS-RISCV.sh'
    stub.write_text('#!/bin/bash\nprintf "%s|%s|%s\\n" "$OPENTS_AUDIO_BACKEND" "$OPENTS_AUDIO_LATENCY_MS" "$1"\n')
    for title,backend,latency in [('SDL 256','sdl','256'),('SDL 512','sdl','512'),('Original','miniaudio','256'),('Sound Off','off','256')]:
        p=root/('OpenTS Audio '+title+'.sh'); shutil.copyfile(packaging/p.name,p)
        subprocess.run(['bash','-n',str(p)],check=True)
        result=subprocess.check_output(['bash',str(p),'argument with spaces'],text=True)
        assert result.strip()==backend+'|'+latency+'|argument with spaces',result
    shutil.copyfile(packaging/'OpenTS-RISCV.sh',stub)
    tools=root/'tools'; tools.mkdir()
    uname=tools/'uname'; uname.write_text('#!/bin/sh\necho riscv64\n'); uname.chmod(0o755)
    game=root/'opents-riscv'; (game/'data').mkdir(parents=True)
    (game/'data/TIBSUN.MIX').write_text('placeholder')
    binary=game/'Game'; binary.write_text('#!/bin/sh\nexit 7\n'); binary.chmod(0o644)
    saves=root/'saves'; saves.mkdir(); sentinel=saves/'keep.sav'; sentinel.write_bytes(b'keep')
    env=os.environ|{'PATH':str(tools)+':'+os.environ['PATH'],'OPENTS_USER_DIR':str(saves)}
    env.pop('OPENTS_AUDIO_BACKEND',None);env.pop('OPENTS_AUDIO_LATENCY_MS',None)
    result=subprocess.run(['bash',str(stub)],env=env)
    assert result.returncode==7 and os.access(binary,os.X_OK)
    assert sentinel.read_bytes()==b'keep'
    assert any('Restoring executable permission' in p.read_text() for p in (saves/'logs').glob('*'))
    logs='\n'.join(p.read_text() for p in (saves/'logs').glob('*'))
    assert 'OPENTS_AUDIO_BACKEND=sdl' in logs and 'OPENTS_AUDIO_LATENCY_MS=256' in logs
    display=saves/'display.cfg'; assert display.read_text()=='custom 1024 576\n'
    display.write_text('custom 800 480\n')
    assert subprocess.run(['bash',str(stub)],env=env).returncode==7
    assert display.read_text()=='custom 800 480\n'
print('PASS four audio launchers: profiles, quoted paths/arguments, Bash syntax; Game permission repair; existing save preserved')
