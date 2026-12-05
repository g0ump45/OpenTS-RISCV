"""Test native platform RPC and rendered parity menus in exact Batocera userspace."""
import hashlib,json,os,shutil,signal,subprocess,time
from pathlib import Path
p=Path(__file__).resolve().parents[1]
lab=Path('/opt/opents-riscv-20261130/batocera44');root=lab/'rootfs'
build=Path('/opt/opents-riscv-parity-20261205/source/build-riscv64')
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
game_sha=sha(build/'bin/Game');guest='/.opents-lab';stage=root/'.opents-lab'/('pt-'+game_sha[:12]);stage.mkdir(exist_ok=True);stage.chmod(0o755)
g=guest+'/'+stage.name
shutil.copy2(build/'bin/Game',stage/'Game');(stage/'Game').chmod(0o755)
helpers=stage/'support';helpers.mkdir(exist_ok=True)
for name in ['opents-platform.py','opents_setup.py','setup-manifests.json']:
    shutil.copy2(p/'packaging'/name,helpers/name);(helpers/name).chmod(0o644)
shutil.copy2(p/'tests/prehardware/platform-services.py',stage/'platform-services.py')
shutil.copy2(build/'lab-bin/render-smoke.so',stage/'render-smoke.so')
out=p/'evidence'/os.environ.get('OPENTS_PARITY_LABEL','feature-parity');out.mkdir(parents=True,exist_ok=True);results=[]
def check(name,command,markers=(),env=None,timeout=240,optional=False):
    only=os.environ.get('OPENTS_PARITY_ONLY')
    if only and name not in only.split(','):return None
    log=out/(name+'.log');start=time.monotonic()
    with log.open('w') as stream:
        process=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait();code=124
    text=log.read_text(errors='replace');missing=[m for m in markers if m not in text]
    status='UNSUPPORTED' if optional and code==77 else 'PASS' if code==0 and not missing else 'FAIL'
    item=dict(name=name,status=status,required=not optional,exit=code,missing=missing,seconds=round(time.monotonic()-start,2),log=log.name)
    results.append(item);print(item,flush=True);return item

check('host-platform-tests',['python3',str(p/'tests/prehardware/platform-services.py')],['Ran 14 tests','OK'])
work=stage/'work';work.mkdir(exist_ok=True);work.chmod(0o777)
user=work/'user';user.mkdir(exist_ok=True);user.chmod(0o777)
base={'OPENTS_LAB_PYTHON_RUNNER':guest+'/qemu-riscv64','LC_ALL':'C','PATH':'/usr/bin:/bin','HOME':g+'/work','OPENTS_USER_DIR':g+'/work/user','OPENTS_DATA_DIR':guest+'/data'}
def guest_command(arguments,environment=None):
    command=['chroot','--userspec=65534:65534',str(root),guest+'/chroot-exec',g+'/work',guest+'/qemu-riscv64','-cpu','sifive-u54']
    for key,value in (base|(environment or {})).items():command+=['-E',key+'='+value]
    return command+arguments
check('target-platform-tests',guest_command(['/usr/bin/python3',g+'/platform-services.py',g+'/support']),['Ran 14 tests','OK'])
engine=[g+'/Game','-DATADIR='+guest+'/data','-USERDIR='+g+'/work/user']
check('native-platform-rpc',guest_command(engine,{'OPENTS_LAB_PLATFORM_PROBE':'1'}),['LAB_PLATFORM_HELPER_PASS'])
# The image is not booted, so DHCP has not populated its runtime resolver.
# Supply only the lab resolver; do not replace any shipped runtime library.
resolver=root/'run/resolv.conf'
if resolver.is_symlink():raise RuntimeError('Unexpected resolver link')
resolver.parent.mkdir(exist_ok=True);shutil.copyfile('/etc/resolv.conf',resolver);resolver.chmod(0o644)
check('secure-live-relay',guest_command(engine,{'OPENTS_LAB_PLATFORM_PROBE':'1','OPENTS_LAB_RELAY_PROBE':'1'}),['LAB_RELAY_PASS'],timeout=90,optional=True)
runtime=stage/'wl';runtime.mkdir(exist_ok=True);runtime.chmod(0o700);os.chown(runtime,65534,65534)
log=(out/'compositor.log').open('w')
compositor=subprocess.Popen(['/usr/sbin/runuser','-u','nobody','--','/usr/bin/weston','--backend=headless-backend.so','--renderer=pixman','--width=1280','--height=720','--socket=pt','--idle-time=0','--no-config'],env={'PATH':'/usr/bin:/bin','XDG_RUNTIME_DIR':str(runtime)},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
try:
    deadline=time.monotonic()+15
    while not (runtime/'pt').exists():
        if compositor.poll() is not None or time.monotonic()>deadline:raise RuntimeError('Compositor failed')
        time.sleep(.1)
    graphics={'LD_LIBRARY_PATH':guest+'/graphics','LIBGL_DRIVERS_PATH':guest+'/graphics/dri','LIBGL_ALWAYS_SOFTWARE':'1','GALLIUM_DRIVER':'softpipe','__EGL_VENDOR_LIBRARY_FILENAMES':guest+'/graphics/50_mesa.json','OPENTS_LAB_SMALL_WINDOW':'1','SDL_VIDEODRIVER':'wayland','SDL_RENDER_DRIVER':'software','SDL_AUDIODRIVER':'dummy','XDG_RUNTIME_DIR':g+'/wl','WAYLAND_DISPLAY':'pt','SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR':'0','OPENTS_AUDIO_BACKEND':'sdl','OPENTS_AUDIO_LATENCY_MS':'256'}
    (user/'display.cfg').write_text('custom 1024 576\n');(user/'display.cfg').chmod(0o666)
    (work/'SPAWN.INI').write_text('[Settings]\nScenario=G_CANYON.MAP\nName=Commander\nSide=0\nColor=4\nAIPlayers=1\nUnitCount=10\nSeed=1729\nCredits=5000\nShortGame=Yes\nBases=Yes\nProtocol=0\n')
    (work/'SPAWN.INI').chmod(0o666)
    # First start via -SPAWN to initialize assets, then open the actual menu
    # feature probe from its engine hook without depending on intro playback.
    check('touch-engine',guest_command(engine+['-SPAWN'],graphics|{'OPENTS_LAB_TOUCH':'1','LD_PRELOAD':g+'/render-smoke.so','OPENTS_LAB_FRAME_LIMIT':'120'}),['LAB_TOUCH_PASS','Game loop finished'])
    check('rendered-parity-menus',guest_command(engine+['-SPAWN'],graphics|{'OPENTS_LAB_PARITY_UI':'1','LD_PRELOAD':g+'/render-smoke.so','OPENTS_LAB_FRAME_LIMIT':'120'}),['LAB_PARITY_UI_PASS'],timeout=240)
    visuals=p/'.local/parity-visuals';visuals.mkdir(parents=True,exist_ok=True)
    for image in work.glob('parity-menu-*.bmp'):shutil.copy2(image,visuals/image.name)
finally:
    if compositor.poll() is None:os.killpg(compositor.pid,signal.SIGTERM);compositor.wait(timeout=10)
    log.close()
report=dict(Game_sha256=game_sha,helper_sha256={name:sha(p/'packaging'/name) for name in ['opents-platform.py','opents_setup.py','setup-manifests.json']},results=results,scope='Exact Batocera v44 userspace, QEMU sifive-u54, lab softpipe graphics, dummy audio. Synthetic private import/update files; rendered menu choices are scripted. Live relay uses two self-owned unlisted peers and creates no public profiles. Physical devices and full multiplayer matches remain hardware tests.')
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if all(r['status']=='PASS' or not r['required'] and r['status']=='UNSUPPORTED' for r in results) else 1)
