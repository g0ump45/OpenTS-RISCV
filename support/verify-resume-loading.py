"""Run real engine sidebar movies against the extracted Batocera image."""
import argparse,hashlib,json,os,shutil,signal,subprocess,time
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--label',default='resume-loading')
parser.add_argument('--profiles',default='save,load,legacy,gdi,nod')
parser.add_argument('--stall',action='store_true')
parser.add_argument('--fixture',type=Path)
args=parser.parse_args()
project=Path(__file__).resolve().parents[1]
lab=Path('/opt/opents-riscv-20261130/batocera44'); root=lab/'rootfs'
build=Path('/opt/opents-riscv-parity-20261205/source/build-riscv64')
sha=hashlib.sha256((build/'bin/Game').read_bytes()).hexdigest()
guest='/.opents-lab'; stage=root/'.opents-lab'
run=stage/('rs-'+sha[:12]); run.mkdir(exist_ok=True); run.chmod(0o755)
g=guest+'/'+run.name
shutil.copy2(build/'bin/Game',run/'Game'); (run/'Game').chmod(0o755)
shutil.copy2(build/'lab-bin/render-smoke.so',run/'render-smoke.so')
runtime=run/'wl'; runtime.mkdir(exist_ok=True); runtime.chmod(0o700); os.chown(runtime,65534,65534)
out=project/'evidence'/args.label; out.mkdir(parents=True,exist_ok=True)
log=(out/'compositor.log').open('w')
p=subprocess.Popen(['/usr/sbin/runuser','-u','nobody','--','/usr/bin/weston','--backend=headless-backend.so','--renderer=pixman','--width=1280','--height=720','--socket=sb','--idle-time=0','--no-config'],env={'PATH':'/usr/bin:/bin','XDG_RUNTIME_DIR':str(runtime)},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
results=[]
try:
    deadline=time.monotonic()+15
    while not (runtime/'sb').exists():
        if p.poll() is not None or time.monotonic()>deadline: raise RuntimeError('Weston failed')
        time.sleep(.1)
    for profile in args.profiles.split(','):
        name=args.label+'-'+profile; work=run/name; work.mkdir(exist_ok=True); work.chmod(0o777)
        user=run/'shared-user'; user.mkdir(exist_ok=True); user.chmod(0o777)
        for filename,text in {'display.cfg':'custom 1024 576\n','SPAWN.INI':'[Settings]\nScenario=G_CANYON.MAP\nName=Commander\nSide=0\nColor=4\nAIPlayers=1\nUnitCount=10\nSeed=1729\nCredits=5000\nShortGame=Yes\nBases=Yes\nProtocol=0\n'}.items():
            f=user/filename; f.write_text(text.replace('Side=0','Side=1') if profile=='nod' else text); f.chmod(0o666)
        env={'LD_LIBRARY_PATH':guest+'/graphics','LIBGL_DRIVERS_PATH':guest+'/graphics/dri','LIBGL_ALWAYS_SOFTWARE':'1','GALLIUM_DRIVER':'softpipe','__EGL_VENDOR_LIBRARY_FILENAMES':guest+'/graphics/50_mesa.json','OPENTS_LAB_SMALL_WINDOW':'1','LD_PRELOAD':g+'/render-smoke.so','OPENTS_AUDIO_BACKEND':'off' if profile=='off' else 'sdl','OPENTS_AUDIO_LATENCY_MS':'512' if profile=='sdl512' else '256','OPENTS_LAB_FRAME_LIMIT':'120','OPENTS_LAB_SIDEBAR':'1','SDL_VIDEODRIVER':'wayland','SDL_RENDER_DRIVER':'software','SDL_AUDIODRIVER':'dummy','XDG_RUNTIME_DIR':g+'/wl','WAYLAND_DISPLAY':'sb','SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR':'0','LC_ALL':'C'}
        if profile in ('save','load','legacy'):
            env['OPENTS_LAB_MOVIE_SAVE']=profile
            if profile=='load' and args.fixture:
                folder=user/'Saved Games';folder.mkdir(exist_ok=True);folder.chmod(0o777)
                shutil.copy2(args.fixture,folder/'LAB_SIDEBAR_RESUME.SAV');(folder/'LAB_SIDEBAR_RESUME.SAV').chmod(0o666)
        else:
            env.pop('OPENTS_LAB_SIDEBAR',None)
            env['OPENTS_LAB_LOADING']='1';env['OPENTS_LAB_FRAME_LIMIT']='20'
        if profile=='legacy':
            old=stage/'runs/20261203T193421Z-c7126a8c40f2/launcher-skirmish-800x480/user'
            candidates=list(old.rglob('QUICKSAVE_SKIRMISH.SAV'))
            assert len(candidates)==1,'Missing pinned old-build save fixture'
            folder=user/'Saved Games';folder.mkdir(exist_ok=True);folder.chmod(0o777)
            shutil.copy2(candidates[0],folder/'LAB_LEGACY.SAV');(folder/'LAB_LEGACY.SAV').chmod(0o666)
        cmd=['/usr/sbin/chroot','--userspec=65534:65534',str(root),guest+'/chroot-exec',g+'/'+name,guest+'/qemu-riscv64','-cpu','sifive-u54']
        for k,v in env.items():cmd+=['-E',k+'='+v]
        cmd += [g+'/Game','-DATADIR='+guest+'/data','-USERDIR='+g+'/shared-user','-SPAWN']
        dest=out/(profile+'.log'); start=time.monotonic()
        with dest.open('w') as logfile:
            proc=subprocess.Popen(cmd,env={'PATH':'/usr/bin:/bin'},stdout=logfile,stderr=subprocess.STDOUT,start_new_session=True)
            try: code=proc.wait(timeout=240)
            except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL);proc.wait();code=124
            finally:
                if proc.poll() is None: os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        text=dest.read_text(errors='replace')
        markers={'save':['LAB_MOVIE_SAVED','SAVING GAME [LAB_SIDEBAR_RESUME.SAV - Minimap resume regression] - Complete'],
                 'load':['LAB_MOVIE_RESTORED','LAB_MOVIE_RESUME_PASS','LAB_MOVIE_IMAGE_PASS','LAB_SIDEBAR_AUDIO non-silent decoded PCM submitted'],
                 'legacy':['LAB_MOVIE_LEGACY_PASS'],
                 'gdi':['LAB_LOADING','text=(628,249)','canvas=1024x576'],
                 'nod':['LAB_LOADING','text=(628,256)','canvas=1024x576']}[profile]+['Game loop finished']
        missing=[m for m in markers if m not in text]
        if profile in ('gdi','nod'):
            visuals=project/'.local/loading-visuals'/profile;visuals.mkdir(parents=True,exist_ok=True)
            captures=list(work.glob('loading-*.bmp'))
            if not captures:missing+=['loading captures']
            for capture in captures:shutil.copy2(capture,visuals/capture.name)
        else:
            visuals=project/'.local/resume-visuals'/args.label/profile;visuals.mkdir(parents=True,exist_ok=True)
            for capture in work.glob('movie-*.bmp'):shutil.copy2(capture,visuals/capture.name)
        results.append({'profile':profile,'status':'PASS' if code==0 and not missing else 'FAIL','exit':code,'missing':missing,'seconds':round(time.monotonic()-start,2),'log':dest.name})
        print(results[-1],flush=True)
finally:
    if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
    log.close()
receipt={'Game_sha256':sha,'scope':'Real save during movie, fresh-process load/resume, old-build save compatibility and GDI/Nod loading text at 1024x576. Batocera userspace/QEMU, dummy audio, lab-only softpipe graphics.','results':results}
(out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n')
raise SystemExit(0 if all(r['status']=='PASS' for r in results) else 1)
