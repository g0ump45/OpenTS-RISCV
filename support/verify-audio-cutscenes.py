"""Supplement the source-bound gate with SDL movie playback on the same Game."""
import hashlib, json, os, shutil, signal, subprocess, time
from pathlib import Path

lab=Path('/opt/opents-riscv-20261130/batocera44')
root=lab/'rootfs'
report=json.loads((Path(__file__).resolve().parents[1]/'evidence/prehardware/report.json').read_text())
run=report['run']; guest='/.opents-lab'; guest_run=guest+'/runs/'+run
stage=root/'.opents-lab'
game=root/(guest_run+'/bin/Game').lstrip('/')
assert hashlib.sha256(game.read_bytes()).hexdigest()==report['artifacts_sha256']['Game']
out=Path(__file__).resolve().parents[1]/'evidence/audio-comparison'
out.mkdir(parents=True,exist_ok=True)
# With live audio, the movie clock follows elapsed playback even when QEMU
# renders slowly. Inject skip earlier than the silent baseline's 30th frame.
hook_source=Path(__file__).resolve().parents[1]/'tests/prehardware/movie-smoke.c'
hook=hook_source.read_text().replace('MovieFrames>=31','MovieFrames>=11').replace('MovieFrames == 10','MovieFrames == 5').replace('MovieFrames == 30','MovieFrames == 10').replace('MovieFrames == 31','MovieFrames == 11')
native_hook=stage/'audio-movie-smoke.c'; native_hook.write_text(hook)
subprocess.run(['clang-18','--target=riscv64-linux-gnu','--gcc-toolchain=/usr','--sysroot=/opt/opents-riscv-20261130/sysroot','-march=rv64gc','-mabi=lp64d','-shared','-fPIC','-fuse-ld=lld','-I/opt/opents-riscv-20261130/sysroot/usr/include/SDL2',str(native_hook),'-lSDL2','-ldl','-o',str(stage/'audio-movie-smoke.so')],check=True)
runtime=stage/('aud-'+report['artifacts_sha256']['Game'][:12])
runtime.mkdir(exist_ok=True); runtime.chmod(0o700); os.chown(runtime,65534,65534)
log=(out/'compositor.log').open('w')
p=subprocess.Popen(['/usr/sbin/runuser','-u','nobody','--','/usr/bin/weston','--backend=headless-backend.so','--renderer=pixman','--width=1280','--height=720','--socket=audio-test','--idle-time=0','--no-config'],env={'PATH':'/usr/bin:/bin','XDG_RUNTIME_DIR':str(runtime)},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
results=[]
try:
    deadline=time.monotonic()+15
    while not (runtime/'audio-test').exists():
        if p.poll() is not None or time.monotonic()>deadline: raise RuntimeError('Weston failed')
        time.sleep(.1)
    for latency in ('256','512'):
        work=root/(guest_run+'/movie-sdl-'+latency).lstrip('/')
        work.mkdir(exist_ok=True); work.chmod(0o777)
        user=work/'user'; user.mkdir(exist_ok=True); user.chmod(0o777)
        cfg=user/'display.cfg'; cfg.write_text('custom 1280 720\n'); cfg.chmod(0o666)
        gwork=guest_run+'/movie-sdl-'+latency
        environment={'LD_LIBRARY_PATH':guest+'/graphics','LIBGL_DRIVERS_PATH':guest+'/graphics/dri','LIBGL_ALWAYS_SOFTWARE':'1','GALLIUM_DRIVER':'softpipe','__EGL_VENDOR_LIBRARY_FILENAMES':guest+'/graphics/50_mesa.json','OPENTS_LAB_SMALL_WINDOW':'1','LD_PRELOAD':guest+'/audio-movie-smoke.so','OPENTS_AUDIO_BACKEND':'sdl','OPENTS_AUDIO_LATENCY_MS':latency,'SDL_VIDEODRIVER':'wayland','SDL_RENDER_DRIVER':'software','SDL_AUDIODRIVER':'dummy','XDG_RUNTIME_DIR':guest+'/'+runtime.name,'WAYLAND_DISPLAY':'audio-test','SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR':'0','LC_ALL':'C'}
        command=['/usr/sbin/chroot','--userspec=65534:65534',str(root),guest+'/chroot-exec',gwork,guest+'/qemu-riscv64','-cpu','sifive-u54']
        for k,v in environment.items(): command+=['-E',k+'='+v]
        command += [guest_run+'/bin/Game','-DATADIR='+guest+'/data','-USERDIR='+gwork+'/user']
        dest=out/('movie-sdl-'+latency+'.log')
        with dest.open('w') as logfile:
            proc=subprocess.Popen(command,env={'PATH':'/usr/bin:/bin'},stdout=logfile,stderr=subprocess.STDOUT,start_new_session=True)
            try: code=proc.wait(timeout=180)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait(); code=124
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGKILL); proc.wait()
        text=dest.read_text(errors='replace')
        markers=['SDL audio: driver=dummy requested='+latency+' ms','Audio: SDL2/dummy','VQA WWLOGO.VQA: opened','skipped','[Movie smoke] PASS actual movie scaling, skip, and return to menu']
        missing=[m for m in markers if m not in text]
        results.append({'name':'movie-sdl-'+latency,'status':'PASS' if code==0 and not missing else 'FAIL','exit':code,'missing_markers':missing,'log':dest.name})
        print(results[-1],flush=True)
finally:
    if p.poll() is None: os.killpg(p.pid,signal.SIGTERM); p.wait(timeout=10)
    log.close()
receipt={'Game_sha256':report['artifacts_sha256']['Game'],'base_gate_run':run,'scope':'Actual VQA playback/skip/menu restoration with SDL queued audio and dummy sink in exact Batocera userspace; no audible output or board performance validation. Harness exits after assertions.','results':results}
(out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n')
raise SystemExit(0 if len(results)==2 and all(x['status']=='PASS' for x in results) else 1)
