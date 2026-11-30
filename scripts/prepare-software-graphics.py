#!/usr/bin/env python3
"""Install an explicit lab-only software GPU layer; never alter image system libraries."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--lab',required=True)
p.add_argument('--sysroot',required=True)
a=p.parse_args()
lab=Path(a.lab).resolve(); sdk=Path(a.sysroot).resolve(); root=lab/'rootfs'
overlay=root/'.opents-lab/graphics'; overlay.mkdir(parents=True,exist_ok=True)
sources=[sdk/'usr/lib/riscv64-linux-gnu',sdk/'lib/riscv64-linux-gnu',sdk/'usr/lib',sdk/'lib']
protected=('libc.so.','libm.so.','libstdc++.so.','libgcc_s.so.','libpthread.so.','libdl.so.','librt.so.','ld-linux','libSDL2')
graphics=('libEGL','libGL','libOpenGL','libgallium','libgbm','libdrm','libLLVM','libglapi')
copied={}
def locate(name):
    for folder in sources:
        candidate=folder/name
        if candidate.is_file(): return candidate
    raise RuntimeError('Missing software graphics dependency: '+name)
def needed(path):
    text=subprocess.check_output(['riscv64-linux-gnu-readelf','-d',str(path)],text=True)
    return re.findall(r'Shared library: \[([^]]+)\]',text)
def image_has(name):
    return any(os.path.lexists(root/folder/name) for folder in ['usr/lib','lib64','lib'])
def copy(name,force=False):
    if name in copied: return
    if name.startswith(protected):
        if not image_has(name): raise RuntimeError('Image lacks protected core dependency '+name)
        return
    if not force and not name.startswith(graphics) and image_has(name): return
    src=locate(name)
    if src.read_bytes()[:6]!=b'\x7fELF\x02\x01': raise RuntimeError('Not an ELF64 library: '+str(src))
    dst=overlay/name; shutil.copyfile(src,dst); dst.chmod(0o644)
    copied[name]=hashlib.sha256(dst.read_bytes()).hexdigest()
    for dep in needed(src): copy(dep)
for name in ['libEGL.so.1','libEGL_mesa.so.0','libGLESv2.so.2','libGLdispatch.so.0','libGL.so.1','libGLX.so.0','libGLX_mesa.so.0']:
    copy(name,True)
dri=overlay/'dri'; dri.mkdir(exist_ok=True)
driver=locate('dri/swrast_dri.so')
shutil.copyfile(driver,dri/'swrast_dri.so'); (dri/'swrast_dri.so').chmod(0o644)
copied['dri/swrast_dri.so']=hashlib.sha256((dri/'swrast_dri.so').read_bytes()).hexdigest()
for dep in needed(driver): copy(dep)
(overlay/'50_mesa.json').write_text(json.dumps({'file_format_version':'1.0.0','ICD':{'library_path':'/.opents-lab/graphics/libEGL_mesa.so.0'}})+'\n')
receipt={'purpose':'Lab-only software GPU emulation. Original Batocera system graphics libraries are not overwritten.','source':'Official Ubuntu riscv64 packages in the isolated development sysroot','driver':'Mesa softpipe','libraries_sha256':copied,'core_libraries':'Batocera libc, libstdc++, libgcc and SDL2 remain in use','hardware_gpu_verified':False}
(lab/'software-graphics.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Prepared isolated software graphics overlay with',len(copied),'libraries')
