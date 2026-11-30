from pathlib import Path
import os, shutil, subprocess, tempfile

source=Path(__file__).resolve().parents[1]/'packaging/OpenTS-RISCV.sh'
with tempfile.TemporaryDirectory(prefix='opents launcher ') as tmp:
    root=Path(tmp)
    launcher=root/'OpenTS-RISCV.sh'
    shutil.copyfile(source,launcher)
    game=root/'opents-riscv'
    game.mkdir()
    tools=root/'tools'
    tools.mkdir()
    uname=tools/'uname'
    uname.write_text('#!/bin/sh\necho riscv64\n')
    uname.chmod(0o755)
    save=root/'isolated saves'
    save.mkdir()
    sentinel=save/'existing.sav'
    sentinel.write_bytes(b'existing save must survive')
    env=os.environ|{'PATH':str(tools)+':'+os.environ['PATH'],'OPENTS_USER_DIR':str(save)}
    def run(expected,**extra):
        result=subprocess.run(['bash',str(launcher)],env=env|extra)
        assert result.returncode==expected,(result.returncode,expected)
        assert sentinel.read_bytes()==b'existing save must survive'
    run(0,OPENTS_DIAGNOSTICS_ONLY='1')
    run(3)
    binary=game/'Game'
    binary.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 7\n')
    binary.chmod(0o755)
    run(4)
    (game/'data').mkdir()
    (game/'data'/'tibsun.mix').write_bytes(b'test placeholder')
    run(7)
    logs='\n'.join(p.read_text() for p in (save/'logs').glob('*.log'))
    assert '-USERDIR='+str(save) in logs
    assert '-DATADIR='+str(game/'data') in logs
    assert 'Game exit status: 7' in logs
    uname.write_text('#!/bin/sh\necho x86_64\n')
    run(2)
print('PASS launcher: architecture, diagnostics, missing engine/data, quoted paths, exit status and existing-save preservation')
