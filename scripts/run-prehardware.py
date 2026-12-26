#!/usr/bin/env python3
"""Run the pre-hardware gate inside the exact extracted Batocera userspace."""
import argparse, atexit, datetime, hashlib, html, json, os, shutil, signal, stat, subprocess, sys, time
from pathlib import Path

REGRESSIONS=['network-timing','hardware-text','lobby','shortcuts','language-resources','audio-cache','audio-decode','audio-event','audio-handle','audio-level','audio-mixer','audio-ring','audio-sdl','audio-stream','autosave','file-case','controller','controller-events','lcw-block','lzo-block','movie-delta','movie-save','priority-queue','save','utf8']
PROBES=['opents-display-test','opents-ui-presentation-test','opents-riscv-portability-test']

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while data:=f.read(4*1024*1024): h.update(data)
    return h.hexdigest()

def elf(path):
    with open(path,'rb') as f: header=f.read(20)
    return header[:6]==b'\x7fELF\x02\x01' and int.from_bytes(header[18:20],'little')==243

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',required=True)
    parser.add_argument('--build',required=True,help='Matching build directory containing bin/Game, lab-bin and portmaster probes')
    parser.add_argument('--data',required=True,help='Read-only source of privately owned game data; never included in reports')
    parser.add_argument('--timeout',type=int,default=300)
    parser.add_argument('--cpu',default='sifive-u54')
    parser.add_argument('--frames',type=int,default=60,help='Gameplay smoke frames per resolution; increase for a longer run')
    args=parser.parse_args()
    if not 1<=args.frames<=10000: parser.error('--frames must be between 1 and 10000')
    source=Path(__file__).resolve().parents[1]
    lab=Path(args.lab).resolve(); root=lab/'rootfs'; build=Path(args.build).resolve(); data=Path(args.data).resolve()
    if os.geteuid()!=0: raise SystemExit('Run this lab in the isolated WSL distribution as root; guests run as nobody.')
    image=json.loads((lab/'image.json').read_text()); ready=json.loads((lab/'rootfs-ready.json').read_text())
    if image['sha256']!=ready['image_sha256']: raise SystemExit('Image/rootfs fingerprint mismatch')
    if not root.is_dir() or root.is_symlink(): raise SystemExit('Expected an extracted rootfs directory')
    devices=root/'dev'
    if devices.is_symlink(): raise SystemExit('Expected a local /dev directory in the extracted image')
    devices.mkdir(exist_ok=True)
    for name,minor in [('null',3),('zero',5),('random',8),('urandom',9)]:
        p=devices/name
        if not p.exists(): os.mknod(p,stat.S_IFCHR|0o666,os.makedev(1,minor))
        p.chmod(0o666)
    game=build/'bin/Game'
    source_fingerprint=json.loads((build/'source-fingerprint.json').read_text())
    software_graphics=json.loads((lab/'software-graphics.json').read_text())
    if not elf(game): raise SystemExit('Expected an ELF64 little-endian RISC-V Game binary')
    runid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+sha(game)[:12]
    output=lab/'reports'/runid; output.mkdir(parents=True)
    (lab/'latest-report.txt').write_text('')
    stage=root/'.opents-lab'; stage.mkdir(exist_ok=True); stage.chmod(0o755)
    guest='/'+stage.relative_to(root).as_posix()
    wayland_parent=stage/'wayland'
    wayland_parent.mkdir(exist_ok=True)
    wayland=wayland_parent/runid
    wayland.mkdir(exist_ok=True); os.chown(wayland,65534,65534); wayland.chmod(0o700)
    compositor_log=(output/'wayland-compositor.log').open('w')
    compositor=subprocess.Popen([shutil.which('runuser'),'-u','nobody','--',shutil.which('weston'),'--backend=headless-backend.so','--renderer=pixman','--width=2560','--height=1440','--socket=wayland-lab','--idle-time=0','--no-config'],env={'PATH':'/usr/bin:/bin','XDG_RUNTIME_DIR':str(wayland)},stdout=compositor_log,stderr=subprocess.STDOUT,start_new_session=True)
    def stop_compositor():
        if compositor.poll() is None:
            os.killpg(compositor.pid,signal.SIGTERM)
            try: compositor.wait(timeout=5)
            except subprocess.TimeoutExpired: os.killpg(compositor.pid,signal.SIGKILL)
        compositor_log.close()
    atexit.register(stop_compositor)
    deadline=time.monotonic()+15
    while not (wayland/'wayland-lab').exists():
        if compositor.poll() is not None or time.monotonic()>deadline: raise SystemExit('Headless Wayland failed; inspect '+str(output/'wayland-compositor.log'))
        time.sleep(0.1)
    run=stage/'runs'/runid; run.mkdir(parents=True); run.chmod(0o755)
    guest_run=guest+'/runs/'+runid
    qemu=shutil.which('qemu-riscv64-static')
    if not qemu: raise SystemExit('Install qemu-user-static')
    shutil.copy2(qemu,stage/'qemu-riscv64'); (stage/'qemu-riscv64').chmod(0o755)
    subprocess.run(['clang-18','-static','-O2',str(source/'tests/prehardware/chroot-exec.c'),'-o',str(stage/'chroot-exec')],check=True)
    (stage/'chroot-exec').chmod(0o755)
    bins=run/'bin'; bins.mkdir()
    artifacts={}
    helper_dir=bins/'support';helper_dir.mkdir()
    for name in ('opents-platform.py','opents_setup.py','setup-manifests.json'):
        shutil.copy2(source/'packaging'/name,helper_dir/name)
        (helper_dir/name).chmod(0o644)
        artifacts['support/'+name]=sha(helper_dir/name)
    required={'Game':game}|{name:build/'portmaster'/name for name in PROBES}|{'lab-'+name:build/'lab-bin'/('lab-'+name) for name in REGRESSIONS}
    required['lab-runtime-probe']=build/'lab-bin/lab-runtime-probe'
    for name,path in required.items():
        if not path.is_file() or not elf(path): raise SystemExit('Missing/wrong-architecture required test binary: '+str(path))
        shutil.copy2(path,bins/name); (bins/name).chmod(0o755); artifacts[name]=sha(path)
    hook=build/'lab-bin/render-smoke.so'
    if not hook.is_file(): raise SystemExit('Missing test interposer: build it with scripts/build-prehardware.sh')
    shutil.copy2(hook,bins/'render-smoke.so')
    ui_hook=build/'lab-bin/ui-smoke.so'
    if not ui_hook.is_file(): raise SystemExit('Missing UI interposer: build it with scripts/build-prehardware.sh')
    shutil.copy2(ui_hook,bins/'ui-smoke.so')
    movie_hook=build/'lab-bin/movie-smoke.so'
    if not movie_hook.is_file(): raise SystemExit('Missing actual-movie test interposer')
    shutil.copy2(movie_hook,bins/'movie-smoke.so')
    for path in (hook,ui_hook,movie_hook): artifacts[path.name]=sha(path)
    results=[]
    def execute(name,target,markers=(),timeout=None,environment=None,cwd=None,required=True,unsupported_exit=None,graphics=False):
        work=run/name; work.mkdir(exist_ok=True); work.chmod(0o777)
        guest_work=guest_run+'/'+name
        environment=environment or {}
        if graphics:
            environment={'LD_LIBRARY_PATH':guest+'/graphics','LIBGL_DRIVERS_PATH':guest+'/graphics/dri','LIBGL_ALWAYS_SOFTWARE':'1','GALLIUM_DRIVER':'softpipe','__EGL_VENDOR_LIBRARY_FILENAMES':guest+'/graphics/50_mesa.json','OPENTS_LAB_SMALL_WINDOW':'1'}|environment
        command=[shutil.which('chroot'),'--userspec=65534:65534',str(root),guest+'/chroot-exec',cwd or guest_work,guest+'/qemu-riscv64','-cpu',args.cpu]
        for k,v in environment.items(): command+=['-E',f'{k}={v}']
        command+=target
        env={'PATH':'/usr/bin:/bin','HOME':guest_work,'SDL_VIDEODRIVER':'wayland','SDL_RENDER_DRIVER':'software','SDL_AUDIODRIVER':'dummy','QEMU_CPU':args.cpu,'LC_ALL':'C','XDG_RUNTIME_DIR':guest+'/wayland/'+runid,'WAYLAND_DISPLAY':'wayland-lab','SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR':'0'}
        start=time.monotonic(); logfile=output/(name+'.log')
        try:
            with logfile.open('w') as log:
                process=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                try: code=process.wait(timeout=timeout or args.timeout)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGTERM)
                    try: process.wait(timeout=3)
                    except subprocess.TimeoutExpired: pass
                    try: os.killpg(process.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    process.wait(); code=124
        except subprocess.TimeoutExpired: code=124
        text=logfile.read_text(errors='replace')
        for launched_log in sorted(work.glob('user/logs/*.log')):
            text+='\n'+launched_log.read_text(errors='replace')
        logfile.write_text(text)
        missing=[marker for marker in markers if marker not in text]
        status='PASS' if code==0 and not missing else 'FAIL'
        if unsupported_exit is not None and code==unsupported_exit: status='UNSUPPORTED'
        row={'name':name,'status':status,'required':required,'exit':code,'seconds':round(time.monotonic()-start,2),'missing_markers':missing,'log':logfile.name,'scope':'Batocera userspace / QEMU / host WSL kernel'+(' / explicit lab-only Mesa softpipe overlay' if graphics else ' / image libraries only')}
        results.append(row)
        print(f'{status}: {name} ({row["seconds"]}s, exit {code})',flush=True)
        (output/'partial-results.json').write_text(json.dumps(results,indent=2)+'\n')
        return row
    guest_bin=guest_run+'/bin/'
    # The target loader resolves only paths inside chroot; no Ubuntu libraries can leak in.
    execute('target-library-loader',['/lib/ld-linux-riscv64-lp64d.so.1','--list',guest_bin+'Game'],['libSDL2','libstdc++','libc.so'])
    execute('image-sdl-capabilities',[guest_bin+'lab-runtime-probe'],['SDL version 2.32.10','Video driver: wayland','Video driver: KMSDRM','Video init status=0'])
    for name in PROBES: execute(name,[guest_bin+name],['PASS'],graphics=name!='opents-riscv-portability-test')
    for name in REGRESSIONS:
        arguments=[guest_bin+'lab-'+name]
        if name=='save': arguments.append(guest_run+'/regression-save')
        execute('regression-'+name,arguments,required=name!='controller',unsupported_exit=77 if name=='controller' else None)
    # Cache only top-level game inputs; no user saves/settings or optional directories are copied.
    private=stage/'data'; private.mkdir(exist_ok=True)
    asset_entries=[]
    for p in sorted(data.iterdir()):
        if not p.is_file() or p.suffix.lower() not in {'.mix','.map','.ini','.vqa','.pal','.shp','.aud'}: continue
        dst=private/p.name
        if not dst.exists() or dst.stat().st_size!=p.stat().st_size or dst.stat().st_mtime_ns!=p.stat().st_mtime_ns:
            shutil.copy2(p,dst)
        dst.chmod(0o644)
        asset_entries.append({'name':p.name,'sha256':sha(dst)})
    if not any(p.name.lower()=='tibsun.mix' for p in private.iterdir()): raise SystemExit('Game data does not contain TIBSUN.MIX')
    dataset_sha=hashlib.sha256(json.dumps(asset_entries,sort_keys=True).encode()).hexdigest()
    binfmt=Path('/proc/sys/fs/binfmt_misc/qemu-riscv64')
    binfmt_ready=binfmt.is_file() and 'enabled' in binfmt.read_text() and 'F' in binfmt.read_text().split('flags:')[-1].splitlines()[0]
    for width,height in [(800,480),(1280,720),(1920,1080)]:
        name=f'launcher-skirmish-{width}x{height}'; work=run/name; work.mkdir(); work.chmod(0o777)
        user=work/'user'; user.mkdir(); user.chmod(0o777)
        (user/'display.cfg').write_text(f'custom {width} {height}\n'); (user/'display.cfg').chmod(0o666)
        spawn='[Settings]\nScenario=G_CANYON.MAP\nName=Commander\nSide=0\nColor=4\nAIPlayers=1\nUnitCount=10\nSeed=1729\nCredits=5000\nShortGame=Yes\nBases=Yes\nProtocol=0\n'
        (user/'SPAWN.INI').write_text(spawn); (work/'SPAWN.INI').write_text(spawn)
        if width==800:
            (user/'KEYBOARD.INI').write_text('[Hotkey]\nQuickSave=116\nQuickLoad=120\nOptions=27\n')
        ports=work/'ports'; ports.mkdir(); portgame=ports/'opents-riscv'; portgame.mkdir()
        shutil.copy2(game,portgame/'Game'); (portgame/'Game').chmod(0o755)
        (portgame/'data').symlink_to(guest+'/data',target_is_directory=True)
        shutil.copy2(source/'packaging/OpenTS-RISCV.sh',ports/'OpenTS-RISCV.sh')
        gwork=guest_run+'/'+name
        if binfmt_ready:
            markers=[f'SMOKE: presented {args.frames} frames; quit queued=1','Game loop finished','Game exit status: 0']
            if width==800: markers+=['LOADING GAME [QUICKSAVE_SKIRMISH.SAV] - Complete']
            row=execute(name,['/bin/bash',gwork+'/ports/OpenTS-RISCV.sh','-SPAWN'],markers,environment={'LD_PRELOAD':guest_bin+'render-smoke.so','OPENTS_USER_DIR':gwork+'/user','OPENTS_LAB_FRAME_LIMIT':str(args.frames),'OPENTS_LAB_SAVE_TEST':'1' if width==800 else '0'},cwd=gwork,graphics=True)
            if width==800:
                saves=list(user.rglob('QUICKSAVE_SKIRMISH.SAV'))
                if len(saves)!=1 or saves[0].stat().st_size<=32 or saves[0].read_bytes()[:4]!=b'OTSV':
                    row['status']='FAIL'; row['missing_save_evidence']=True
                else: row['live_save_sha256']=sha(saves[0]); row['live_save_bytes']=saves[0].stat().st_size
        else:
            results.append({'name':name,'status':'BLOCKED','exit':None,'seconds':0,'log':'','reason':'Static RISC-V binfmt registration is required for the actual Bash launcher and its child commands.'})
    # Exercise both SDL latency requests and the no-audio comparison through the
    # actual launcher. The dummy audio sink checks callbacks, not audible output.
    for backend,latency in [('sdl','256'),('sdl','512'),('off','256')]:
        name=f'audio-{backend}-{latency}'
        work=run/name; work.mkdir(); work.chmod(0o777)
        user=work/'user'; user.mkdir(); user.chmod(0o777)
        (user/'display.cfg').write_text('custom 1280 720\n'); (user/'display.cfg').chmod(0o666)
        shutil.copy2(run/'launcher-skirmish-1280x720'/'SPAWN.INI',user/'SPAWN.INI')
        gwork=guest_run+'/'+name
        ports=guest_run+'/launcher-skirmish-1280x720/ports'
        markers=['Game loop finished','Game exit status: 0',f'SMOKE: presented {args.frames} frames; quit queued=1']
        markers+=['SDL audio: driver=dummy requested='+latency+' ms','Audio: SDL2/dummy'] if backend=='sdl' else ['Audio: explicitly disabled for comparison']
        execute(name,['/bin/bash',ports+'/OpenTS-RISCV.sh','-SPAWN'],markers,environment={'LD_PRELOAD':guest_bin+'render-smoke.so','OPENTS_USER_DIR':gwork+'/user','OPENTS_LAB_FRAME_LIMIT':str(args.frames),'OPENTS_AUDIO_BACKEND':backend,'OPENTS_AUDIO_LATENCY_MS':latency},cwd=gwork,graphics=True)
    # Full game UI driver; captures stay local because they contain game artwork.
    name='game-menu-navigation'; work=run/name; work.mkdir(); work.chmod(0o777)
    user=work/'user'; user.mkdir(); user.chmod(0o777)
    (user/'display.cfg').write_text('custom 1920 1080\n')
    (user/'display.cfg').chmod(0o666)
    shutil.copy2(run/'launcher-skirmish-1920x1080'/'SPAWN.INI',work/'SPAWN.INI')
    execute(name,[guest_bin+'Game','-DATADIR='+guest+'/data','-USERDIR='+guest_run+'/'+name+'/user','-SPAWN'],['LAB_UI_PASS','Game loop finished'],environment={'LD_PRELOAD':guest_bin+'ui-smoke.so'},graphics=True)
    movie_work=run/'actual-cutscene'; movie_work.mkdir(); movie_work.chmod(0o777)
    movie_user=movie_work/'user'; movie_user.mkdir(); movie_user.chmod(0o777)
    (movie_user/'display.cfg').write_text('custom 1920 1080\n')
    movie_result=execute('actual-cutscene',[guest_bin+'Game','-DATADIR='+guest+'/data','-USERDIR='+guest_run+'/actual-cutscene/user'],['VQA WWLOGO.VQA: opened 640x400','VQA WWLOGO.VQA: playback ended','skipped','[Movie smoke] PASS actual movie scaling, skip, and return to menu'],environment={'LD_PRELOAD':guest_bin+'movie-smoke.so'},graphics=True)
    movie_result['scope']='Actual WWLOGO playback, aspect ratio, skip and presentation restoration; focused harness exits after assertions. Normal shutdown is tested by the skirmish cases.'
    # Version output is obtained from the guest rather than following absolute image symlinks on the host.
    execute('image-version',['/bin/cat','/usr/share/batocera/batocera.version'],['44'])
    execute('image-libc-version',['/bin/bash','-c','getconf GNU_LIBC_VERSION'],['glibc 2.43'])
    visuals=output/'visuals'; visuals.mkdir()
    for capture in work.glob('*.bmp'):
        shutil.copy2(capture,visuals/capture.name)
    for capture in movie_work.glob('*.bmp'):
        shutil.copy2(capture,visuals/capture.name)
    expected=['game-before.bmp','menu-1080.bmp','custom-1080.bmp','game-after.bmp']
    captures=[]
    for name in expected:
        p=visuals/name
        item={'name':name,'nonblank':False}
        if p.is_file():
            raw=p.read_bytes()
            if raw[:2]==b'BM':
                offset=int.from_bytes(raw[10:14],'little'); bits=int.from_bytes(raw[28:30],'little')
                if bits in (24,32):
                    pixels=memoryview(raw)[offset:]; stride=bits//8
                    lit=sum(1 for i in range(0,len(pixels)-stride+1,stride) if any(pixels[i:i+3]))
                    item.update(sha256=sha(p),nonblank=lit>len(pixels)//stride//20)
        captures.append(item)
    visual_ok=all(c['nonblank'] for c in captures)
    (output/'visual-captures.log').write_text(json.dumps(captures,indent=2)+'\n')
    results.append({'name':'visual-capture-evidence','status':'PASS' if visual_ok else 'FAIL','exit':0 if visual_ok else 1,'seconds':0,'log':'visual-captures.log','scope':'Captured nonblank game/menu frames; correctness still requires visual review.'})
    start=time.monotonic()
    with (output/'packaging-guards.log').open('w') as log:
        guard=subprocess.run([sys.executable,str(source/'tests/prehardware/package-gates.py')],stdout=log,stderr=subprocess.STDOUT,timeout=120)
    results.append({'name':'packaging-guards','status':'PASS' if guard.returncode==0 else 'FAIL','exit':guard.returncode,'seconds':round(time.monotonic()-start,2),'log':'packaging-guards.log','scope':'Host packaging refusal contracts; not a target-runtime test'})
    failure=any(r['status'] in ('FAIL','BLOCKED') or (r.get('required',True) and r['status']!='PASS') for r in results)
    report={'run':runid,'automated_gate':'FAIL' if failure else 'PASS','eligible_for_hardware_test':not failure,'mode':'Batocera v44 userspace extracted from the exact supplied image; graphical cases explicitly add a lab-only software GPU. No board firmware or Batocera kernel is booted.','image':image,'artifacts_sha256':artifacts,'private_data_set_sha256':dataset_sha,'cpu':args.cpu,'qemu':subprocess.check_output([qemu,'--version'],text=True).splitlines()[0],'host_kernel':os.uname().release,'results':results,'manual_hardware_checks':['VisionFive 2 GPU/KMS/HDMI behavior','Physical controller mapping, deadzones and hotplug','Audio device output and synchronization','Suspend/resume and long-session stability'],'additional_manual_coverage':['Existing ARM64/Android saved-game fixtures and wider live save/reload scenarios','Campaign progression and representative actual cutscenes','Visual review of captured game/menu frames'],'assets_uploaded':False}
    report.update(source_fingerprint=source_fingerprint,software_graphics=software_graphics,smoke_frames_per_resolution=args.frames,rendering_window='640x360 for full-game emulation; logical game resolutions remain 800x480, 1280x720 and 1920x1080',virtual_joystick_backend='Not compiled into the target SDL; recorded as UNSUPPORTED, never as PASS')
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    rows=''.join(f'<tr><td>{html.escape(r["name"])}</td><td class="{r["status"]}">{r["status"]}</td><td>{r["seconds"]}</td><td><a href="{html.escape(r["log"])}">log</a></td></tr>' for r in results)
    page='<!doctype html><meta charset="utf-8"><title>OpenTS-RISCV pre-hardware report</title><style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:0 20px;background:#101923;color:#e8f0f8}a{color:#93c9ff}table{border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #40505d}.PASS{color:#77e1aa}.FAIL,.BLOCKED{color:#ff9a9a}code{word-break:break-all}</style>'
    page+=f'<h1>Pre-hardware automated gate: {report["automated_gate"]}</h1><p>Build SHA-256: <code>{artifacts["Game"]}</code></p><p>{html.escape(report["mode"])}</p><p>Image SHA-256: <code>{image["sha256"]}</code></p><table><tr><th>Check</th><th>Result</th><th>Seconds</th><th>Evidence</th></tr>{rows}</table><h2>Still requires separate evidence</h2><ul>'
    page+='<li>Graphical checks use an explicit Ubuntu Mesa softpipe layer with Batocera SDL; the original PowerVR driver is not emulated or replaced.</li><li>The target virtual-joystick backend is unavailable and is reported separately. Synthetic controller events are tested; physical mapping remains unverified.</li>'
    page+=''.join('<li>'+html.escape(x)+'</li>' for x in report['manual_hardware_checks']+report['additional_manual_coverage'])+'</ul><p>Game assets and screenshots stay in the private lab. No build is sent or released by this command.</p><p><a href="report.json">Machine-readable report</a></p>'
    for capture in sorted(visuals.glob('*.bmp')):
        page+='<h2>'+html.escape(capture.stem)+'</h2><img style="max-width:100%" src="visuals/'+html.escape(capture.name)+'">'
    (output/'report.html').write_text(page)
    (lab/'latest-report.txt').write_text(str(output/'report.html')+'\n')
    print('REPORT:',output/'report.html',flush=True)
    raise SystemExit(1 if failure else 0)

if __name__=='__main__': main()
