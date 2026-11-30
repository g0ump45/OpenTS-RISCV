#!/usr/bin/env python3
"""Prepare and test against a pinned Batocera image without booting board firmware."""
import argparse, concurrent.futures, gzip, hashlib, json, os, re, shutil, struct, subprocess, time, urllib.request
from pathlib import Path

IMAGE_URL='https://mirrors.o2switch.fr/batocera/jh7110/stable/last/batocera-jh7110-44-20261122.img.gz'

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while data:=f.read(4*1024*1024): h.update(data)
    return h.hexdigest()

def download(lab,url,workers):
    target=lab/Path(url).name
    receipt=lab/'image.json'
    if target.is_file() and receipt.is_file():
        old=json.loads(receipt.read_text())
        if old.get('url')==url and old.get('bytes')==target.stat().st_size and old.get('sha256')==digest(target):
            return target
    with urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),timeout=60) as r:
        size=int(r.headers['Content-Length']); etag=r.headers.get('ETag'); modified=r.headers.get('Last-Modified')
    if target.exists() and target.stat().st_size==size and receipt.exists():
        old=json.loads(receipt.read_text())
        if old['url']==url and old['sha256']==digest(target): return target
        raise RuntimeError('Existing image does not match its pinned receipt')
    chunks=lab/'download-parts'; chunks.mkdir(exist_ok=True)
    pin={'url':url,'bytes':size,'etag':etag,'last_modified':modified}
    part_receipt=chunks/'source.json'
    if part_receipt.exists() and json.loads(part_receipt.read_text())!=pin:
        raise RuntimeError('Cached ranges belong to a different image; use a fresh lab directory')
    part_receipt.write_text(json.dumps(pin,indent=2)+'\n')
    stride=(size+workers-1)//workers
    def fetch(i):
        start=i*stride; end=min(size,start+stride)-1; p=chunks/str(i)
        if p.exists() and p.stat().st_size==end-start+1: return p
        request=urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}','If-Range':etag or modified})
        with urllib.request.urlopen(request,timeout=120) as r:
            if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{size}':
                raise RuntimeError('Server did not honor exact byte range')
            if etag and r.headers.get('ETag')!=etag: raise RuntimeError('Image changed during download')
            with p.open('wb') as out: shutil.copyfileobj(r,out,1024*1024)
        if p.stat().st_size!=end-start+1: raise RuntimeError('Incomplete image range')
        print(f'Downloaded image part {i+1}/{workers}',flush=True)
        return p
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool: parts=list(pool.map(fetch,range(workers)))
    temporary=target.with_suffix(target.suffix+'.assembling')
    with temporary.open('wb') as out:
        for p in parts:
            with p.open('rb') as src: shutil.copyfileobj(src,out,4*1024*1024)
    temporary.replace(target)
    receipt.write_text(json.dumps({'url':url,'bytes':size,'etag':etag,'last_modified':modified,'sha256':digest(target),'publisher_checksum':'Not provided in the supplied directory listing; local SHA-256 pins the retrieved bytes.'},indent=2)+'\n')
    return target

def partition_offsets(image):
    with image.open('rb') as f:
        mbr=f.read(512)
        if mbr[510:512]!=b'\x55\xaa': raise RuntimeError('No MBR signature')
        entries=[mbr[446+i*16:462+i*16] for i in range(4)]
        if any(e[4]==0xee for e in entries):
            f.seek(512); header=f.read(92)
            if header[:8]!=b'EFI PART': raise RuntimeError('Invalid GPT header')
            table,count,entry_size=struct.unpack_from('<QII',header,72)
            if count>4096 or entry_size<128 or entry_size>4096: raise RuntimeError('Invalid GPT dimensions')
            for i in range(count):
                f.seek(table*512+i*entry_size); e=f.read(entry_size)
                if e[:16]!=bytes(16): yield struct.unpack_from('<Q',e,32)[0]*512
        else:
            for e in entries:
                if e[4] and struct.unpack_from('<I',e,12)[0]: yield struct.unpack_from('<I',e,8)[0]*512

def prepare(args):
    lab=Path(args.lab).resolve(); lab.mkdir(parents=True,exist_ok=True)
    compressed=Path(args.image).resolve() if args.image else download(lab,args.url,args.workers)
    if args.image:
        (lab/'image.json').write_text(json.dumps({'url':args.url,'local_image':str(compressed),'bytes':compressed.stat().st_size,'sha256':digest(compressed)},indent=2)+'\n')
    image=lab/'disk.img'
    if not image.exists():
        partial=lab/'disk.img.partial'
        with gzip.open(compressed,'rb') as src,partial.open('wb') as out: shutil.copyfileobj(src,out,4*1024*1024)
        partial.replace(image)
    squash=lab/'batocera.squashfs'
    if not squash.exists():
        found=False
        for offset in partition_offsets(image):
            for name in ('::/boot/batocera','::/batocera'):
                result=subprocess.run(['mcopy','-o','-i',f'{image}@@{offset}',name,str(squash)],capture_output=True)
                if result.returncode==0:
                    found=True; break
            if found: break
        if not found: raise RuntimeError('Could not locate the Batocera root filesystem in a FAT image partition')
    root=lab/'rootfs'
    ready=lab/'rootfs-ready.json'
    if ready.exists() and json.loads(ready.read_text())['image_sha256']!=json.loads((lab/'image.json').read_text())['sha256']:
        raise RuntimeError('Root filesystem belongs to a different image; use a fresh lab directory')
    if not ready.exists():
        if root.exists(): raise RuntimeError('Partial rootfs exists; use a fresh lab directory or inspect it before removing it')
        subprocess.run(['unsquashfs','-no-progress','-d',str(root),str(squash)],check=True)
        ready.write_text(json.dumps({'image_sha256':json.loads((lab/'image.json').read_text())['sha256'],'squashfs_sha256':digest(squash)},indent=2)+'\n')
    print('Prepared exact-image runtime:',root,flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare'])
    parser.add_argument('--lab',required=True)
    parser.add_argument('--image',help='Existing complete .img.gz; avoids downloading')
    parser.add_argument('--url',default=IMAGE_URL)
    parser.add_argument('--workers',type=int,choices=range(1,17),default=8)
    args=parser.parse_args()
    prepare(args)

if __name__=='__main__': main()
