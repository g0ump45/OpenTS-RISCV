# SPDX-License-Identifier: GPL-3.0-or-later
"""Transactional data-only import, pinned downloads and opt-in update staging."""
import contextlib, ctypes, ctypes.util, fcntl, hashlib, io, json, os, re, struct
try:
    import lzma
except ImportError:
    lzma=None
import shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, zipfile, zlib
from pathlib import Path, PurePosixPath

USER=Path(os.environ.get('OPENTS_USER_DIR','/userdata/saves/opents-riscv'))
DATA=Path(os.environ.get('OPENTS_DATA_DIR','/userdata/roms/ports/opents-riscv/data'))
HERE=Path(__file__).resolve().parent
LIMIT=8*1024**3
EXTENSIONS={'MIX','VQA','AUD','INI','PKT','MPR','MAP','PAL','PCX','SHP','VXL','HVA','TEM','SNO'}
BUILD_VERSION=(1,2,0)

def atomic(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_name(path.name+'.tmp')
    with temp.open('w') as stream:json.dump(value,stream);stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)

locale_code='en'
def status(message,state='running'):
    if locale_code in ('de','es','fr'):
        for row in (
            ('Preparing files...','Vorbereitung...','Preparando archivos...','Preparation...'),
            ('Downloading ','Download: ','Descargando ','Telechargement : '),
            ('Verifying ','Pruefe ','Verificando ','Verification : '),
            ('Installing ','Installiere ','Instalando ','Installation : '),
            ('Unpacking ','Entpacke ','Extrayendo ','Extraction : '),
            ('Complete. Close and reopen the game.','Fertig. Spiel neu starten.','Listo. Reinicia el juego.','Termine. Relancez le jeu.'),
            ('Operation failed; original files preserved. Check free space and network.','Fehler. Speicher und Netzwerk pruefen.','Error. Comprueba el espacio y la red.','Erreur. Verifiez le stockage et le reseau.')):
            if message.startswith(row[0]):
                message=row[('en','de','es','fr').index(locale_code)]+message[len(row[0]):];break
    atomic(USER/'.setup-progress.json',{'state':state,'message':message,'time':time.time()})

def checkpoint(message=None):
    if (USER/'.setup-cancel').exists():raise InterruptedError('Cancelled; existing files preserved.')
    if message:status(message)

def destination(name):
    name=name.replace('\\','/')
    if name.startswith('/') or ':' in name or '\0' in name or any(p in ('.','..') for p in name.split('/')):raise ValueError('Unsafe archive path')
    leaf=PurePosixPath(name).name.upper()
    if not re.fullmatch('[A-Z0-9][A-Z0-9_. -]*',leaf):return None
    if leaf in ('SUN.INI','KEYBOARD.INI','DDRAW.INI') or leaf.startswith(('SPAWN','QUEST_')):return None
    return leaf if leaf=='LANGUAGE.DLL' or leaf.rsplit('.',1)[-1] in EXTENSIONS else None

def plan(paths):
    roots=set()
    for path in paths:
        destination(path)
        if PurePosixPath(path).name.upper()=='TIBSUN.MIX':roots.add(str(PurePosixPath(path).parent))
    if not roots:raise ValueError('No TIBSUN.MIX found in the selected game data')
    depth=min(len(PurePosixPath(p).parts) if p!='.' else 0 for p in roots)
    roots=[p for p in roots if (len(PurePosixPath(p).parts) if p!='.' else 0)==depth]
    if len(roots)!=1:raise ValueError('Choose one installation folder; multiple games were found')
    root='' if roots[0]=='.' else roots[0]+'/'
    result={};priorities={}
    for path in paths:
        if not path.startswith(root):continue
        name=destination(path)
        if not name:continue
        relative=path[len(root):];parts=relative.split('/')
        priority=0 if len(parts)==1 else 1 if len(parts)==2 and parts[0].upper() in ('INI','MIX','MOVIES') else 2
        if name in priorities and priority==priorities[name] and path!=result[name]:raise ValueError('Conflicting copies of '+name)
        if name not in priorities or priority<priorities[name]:result[name]=path;priorities[name]=priority
    return result

def copy_checked(source,target,expected=None,crc=None):
    count=checksum=0
    with target.open('wb') as output:
        while True:
            checkpoint();chunk=source.read(65536)
            if not chunk:break
            count+=len(chunk)
            if count>LIMIT or expected is not None and count>expected:raise ValueError('File exceeds expected size')
            checksum=zlib.crc32(chunk,checksum);output.write(chunk)
        output.flush();os.fsync(output.fileno())
    if not count or expected is not None and count!=expected or crc is not None and checksum!=crc:raise ValueError('File failed size/CRC verification: '+target.name)
    return count

def import_data(source,stage):
    source=Path(source).expanduser()
    if source.is_symlink():raise ValueError('Choose a real folder or ZIP')
    if source.is_dir():
        files={p.relative_to(source).as_posix():p for p in source.rglob('*') if p.is_file() and not p.is_symlink()}
        mapping=plan(files);total=sum(files[p].stat().st_size for p in mapping.values())
        if total>LIMIT:raise ValueError('Import exceeds 8 GiB')
        for name,path in mapping.items():
            checkpoint('Importing '+name)
            with files[path].open('rb') as stream:copy_checked(stream,stage/name,files[path].stat().st_size)
    else:
        with zipfile.ZipFile(source) as archive:
            entries=archive.infolist()
            if len(entries)>10000:raise ValueError('Too many archive files')
            names=[p.filename for p in entries if not p.is_dir()]
            if len(set(names))!=len(names):raise ValueError('Duplicate ZIP entries')
            mapping=plan(names);total=0
            for name,path in mapping.items():
                info=archive.getinfo(path)
                if ((info.external_attr>>16)&0o170000)==0o120000:raise ValueError('Archive links are not allowed')
                total+=info.file_size
                if total>LIMIT:raise ValueError('Import exceeds 8 GiB')
                checkpoint('Importing '+name)
                with archive.open(info) as stream:copy_checked(stream,stage/name,info.file_size,info.CRC)

def verify(path,pack):
    if path.stat().st_size!=pack['bytes']:raise ValueError('Download has the wrong size')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        while chunk:=stream.read(65536):checkpoint();digest.update(chunk)
    if digest.hexdigest()!=pack['sha256']:raise ValueError('Download checksum does not match; source may have changed')

class HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,msg,headers,url):
        if not url.startswith('https://'):raise ValueError('HTTPS download required')
        return super().redirect_request(request,fp,code,msg,headers,url)

def retry(fn):
    for attempt in range(3):
        try:return fn()
        except InterruptedError:raise
        except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
            if attempt==2 or isinstance(exc,urllib.error.HTTPError) and exc.code<500 and exc.code not in (408,429):raise
            for _ in range(10*(attempt+1)):checkpoint();time.sleep(.1)

def download(pack,directory):
    return retry(lambda:download_once(pack,directory))

def download_once(pack,directory):
    if Path(pack['name']).name!=pack['name'] or pack['name'] in ('.','..'):raise ValueError('Invalid download filename')
    directory.mkdir(parents=True,exist_ok=True);path=directory/pack['name'];url=pack['url']
    if not url.startswith('https://'):raise ValueError('HTTPS download required')
    if path.exists() and path.stat().st_size==pack['bytes']:verify(path,pack);return path
    offset=path.stat().st_size if path.exists() else 0
    if offset>pack['bytes']:path.unlink();offset=0
    request=urllib.request.Request(url,headers={'User-Agent':'OpenTS-RISCV/1.2.0','Range':'bytes='+str(offset)+'-'} if offset else {'User-Agent':'OpenTS-RISCV/1.2.0'})
    with urllib.request.build_opener(HTTPSRedirect).open(request,timeout=30) as response:
        if offset and (response.status!=206 or not response.headers.get('Content-Range','').startswith('bytes '+str(offset)+'-')):offset=0
        with path.open('ab' if offset else 'wb') as stream:
            count=offset;last=0
            while chunk:=response.read(65536):
                checkpoint();count+=len(chunk)
                if count>pack['bytes']:raise ValueError('Download exceeds pinned size')
                stream.write(chunk)
                if time.monotonic()-last>1:status('Downloading '+pack.get('label',pack['name'])+': '+str(count*100//pack['bytes'])+'%');last=time.monotonic()
            stream.flush();os.fsync(stream.fileno())
    if count<pack['bytes']:raise ConnectionError('Incomplete download')
    checkpoint('Verifying '+pack['name']);verify(path,pack);return path

class RawLZMA:
    def __init__(self,stream,pack):
        self.native=None
        if lzma is None:
            self.native=ArchiveLZMA(stream,pack);return
        self.stream=stream;self.remaining=pack['packed'];self.buffer=b''
        p=pack['properties'];lc=p%9;p//=9;lp=p%5;pb=p//5
        self.decoder=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[{'id':lzma.FILTER_LZMA1,'dict_size':pack['dictionary'],'lc':lc,'lp':lp,'pb':pb}])
        stream.seek(pack['offset'])
    def read(self,n):
        if self.native:return self.native.read(n)
        n=min(n,65536)
        while len(self.buffer)<n and not self.decoder.eof:
            data=b''
            if self.decoder.needs_input:
                data=self.stream.read(min(65536,self.remaining));self.remaining-=len(data)
                if not data:raise ValueError('Truncated compressed package')
            self.buffer+=self.decoder.decompress(data,max_length=65536-len(self.buffer))
        result=self.buffer[:n];self.buffer=self.buffer[n:];return result

class ArchiveLZMA:
    """Batocera omits _lzma; its existing libarchive decodes the same stream."""
    def __init__(self,stream,pack):
        self.handle=None;self.path=None
        file=tempfile.NamedTemporaryFile(prefix='.raw-lzma-',suffix='.lzma',dir=USER,delete=False)
        self.path=Path(file.name)
        try:
            file.write(bytes([pack['properties']])+struct.pack('<I',pack['dictionary'])+b'\xff'*8)
            stream.seek(pack['offset']);remaining=pack['packed']
            while remaining:
                checkpoint();chunk=stream.read(min(remaining,65536))
                if not chunk:raise ValueError('Truncated compressed package')
                file.write(chunk);remaining-=len(chunk)
            file.close()
            lib=ctypes.CDLL(ctypes.util.find_library('archive') or 'libarchive.so.13')
            def api(name,result,args):
                f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
            ptr=ctypes.c_void_p;integer=ctypes.c_int
            new=api('archive_read_new',ptr,[]);filters=api('archive_read_support_filter_all',integer,[ptr]);raw=api('archive_read_support_format_raw',integer,[ptr]);open_file=api('archive_read_open_filename',integer,[ptr,ctypes.c_char_p,ctypes.c_size_t]);next_entry=api('archive_read_next_header',integer,[ptr,ctypes.POINTER(ptr)])
            self.get=api('archive_read_data',ctypes.c_ssize_t,[ptr,ptr,ctypes.c_size_t]);self.free=api('archive_read_free',integer,[ptr]);self.lib=lib
            self.handle=new();filters(self.handle);raw(self.handle)
            if open_file(self.handle,os.fsencode(self.path),65536)!=0:raise ValueError('Could not open compressed stream')
            entry=ptr()
            if next_entry(self.handle,ctypes.byref(entry))!=0:raise ValueError('Compressed stream header is invalid')
        except BaseException:
            file.close();self.close();raise
    def read(self,n):
        buffer=ctypes.create_string_buffer(min(n,65536));count=self.get(self.handle,buffer,len(buffer))
        if count<0:raise ValueError('Compressed stream failed verification')
        return buffer.raw[:count]
    def close(self):
        if self.handle:self.free(self.handle);self.handle=None
        if self.path:self.path.unlink(missing_ok=True);self.path=None
    def __del__(self):self.close()

class Limited:
    def __init__(self,stream,size):self.stream=stream;self.remaining=size
    def read(self,n):
        if not self.remaining:return b''
        result=self.stream.read(min(n,self.remaining));self.remaining-=len(result);return result

def extract_raw(path,pack,stage):
    with path.open('rb') as file:
        stream=RawLZMA(file,pack);position=0
        for entry in pack['entries']:
            checkpoint('Unpacking '+entry['name'])
            if destination(entry['name'])!=entry['name'] or entry['offset']<position:raise ValueError('Invalid extraction manifest')
            skip=entry['offset']-position
            while skip:
                checkpoint();chunk=stream.read(min(skip,65536))
                if not chunk:raise ValueError('Truncated package')
                skip-=len(chunk)
            copy_checked(Limited(stream,entry['bytes']),stage/entry['name'],entry['bytes'],entry['crc'])
            position=entry['offset']+entry['bytes']

def extract_zip(path,pack,stage,keep_menu=False):
    with zipfile.ZipFile(path) as archive:
        entries={e['name']:e for e in pack['entries']};found=set()
        for item in archive.infolist():
            name=destination(item.filename)
            if name not in entries:continue
            if name in found:raise ValueError('Duplicate localized file')
            e=entries[name]
            if item.file_size!=e['bytes'] or item.CRC!=e['crc']:raise ValueError('Localized file changed')
            checkpoint('Unpacking '+name)
            if not keep_menu or name!='GMENU.MIX':
                with archive.open(item) as stream:copy_checked(stream,stage/name,e['bytes'],e['crc'])
            found.add(name)
        if found!=set(entries):raise ValueError('Missing localized game files')

def extract_spanish(path,pack,stage):
    lib=ctypes.CDLL(ctypes.util.find_library('archive') or 'libarchive.so.13')
    def api(name,result,args):
        f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
    ptr=ctypes.c_void_p;integer=ctypes.c_int
    new=api('archive_read_new',ptr,[]);support=api('archive_read_support_format_all',integer,[ptr]);filters=api('archive_read_support_filter_all',integer,[ptr])
    open_file=api('archive_read_open_filename',integer,[ptr,ctypes.c_char_p,ctypes.c_size_t]);next_entry=api('archive_read_next_header',integer,[ptr,ctypes.POINTER(ptr)])
    pathname=api('archive_entry_pathname',ctypes.c_char_p,[ptr]);size=api('archive_entry_size',ctypes.c_int64,[ptr]);read=api('archive_read_data',ctypes.c_ssize_t,[ptr,ptr,ctypes.c_size_t]);free=api('archive_read_free',integer,[ptr])
    handle=new();expected={e['path'].lower():e for e in pack['entries']};found=set()
    try:
        support(handle);filters(handle)
        if open_file(handle,os.fsencode(path),65536)!=0:raise ValueError('Could not open Spanish archive')
        entry=ptr();buffer=ctypes.create_string_buffer(65536)
        while True:
            result=next_entry(handle,ctypes.byref(entry))
            if result==1:break
            if result<0:raise ValueError('Spanish archive decoding failed')
            key=pathname(entry).decode('utf-8').replace('\\','/').lower();wanted=expected.get(key)
            if not wanted:continue
            if key in found or size(entry)!=wanted['bytes']:raise ValueError('Spanish archive entry changed')
            checkpoint('Unpacking '+wanted['name']);count=0
            with (stage/wanted['name']).open('wb') as stream:
                while True:
                    checkpoint();n=read(handle,buffer,len(buffer))
                    if n<0:raise ValueError('Spanish archive is corrupt')
                    if not n:break
                    count+=n
                    if count>wanted['bytes']:raise ValueError('Spanish file is too large')
                    stream.write(buffer.raw[:n])
            if count!=wanted['bytes']:raise ValueError('Spanish file is truncated')
            found.add(key)
        if found!=set(expected):raise ValueError('Missing Spanish files')
    finally:free(handle)

def spanish_url(page):
    from html.parser import HTMLParser
    from urllib.parse import urljoin,urlsplit
    class Parser(HTMLParser):
        url=None
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if tag=='a' and a.get('id')=='downloadButton':self.url=a.get('href')
    with urllib.request.urlopen(page,timeout=30) as response:body=response.read(1024*1024).decode('utf-8','replace')
    parser=Parser();parser.feed(body);url=urljoin(page,parser.url or '')
    uri=urlsplit(url)
    if uri.scheme!='https' or uri.username or uri.port not in (None,443) or not re.fullmatch(r'download[0-9]+\.mediafire\.com',uri.hostname or ''):raise ValueError('Spanish download link changed; import the translation folder instead')
    return url

def commit_data(stage,language=None):
    DATA.mkdir(parents=True,exist_ok=True);backup=stage/'backup';backup.mkdir()
    installed=[];old=[];removed=[]
    try:
        for file in list(stage.iterdir()):
            if not file.is_file() or destination(file.name)!=file.name:continue
            checkpoint('Installing '+file.name);target=DATA/file.name
            if target.is_symlink():raise ValueError('Data destination contains a link')
            if target.exists():shutil.copy2(target,backup/file.name);old.append(file.name)
            temp=DATA/('.opents-install-'+file.name)
            try:shutil.copyfile(file,temp);os.replace(temp,target)
            finally:temp.unlink(missing_ok=True)
            installed.append(file.name)
        if language:
            managed=USER/'.language-managed.json'
            previous=json.loads(managed.read_text()) if managed.exists() else []
            current=[p.name for p in stage.iterdir() if p.is_file() and destination(p.name)==p.name]
            for name in previous:
                if name in current or destination(name)!=name:continue
                target=DATA/name
                if target.is_file() and not target.is_symlink():shutil.copy2(target,backup/name);target.unlink();removed.append(name)
            atomic(managed,current)
            temp=USER/'.opents-game-language.tmp';temp.write_text(language+'\n');os.replace(temp,USER/'.opents-game-language')
    except BaseException:
        for name in installed:
            if name in old:shutil.copyfile(backup/name,DATA/name)
            else:(DATA/name).unlink(missing_ok=True)
        for name in removed:shutil.copyfile(backup/name,DATA/name)
        raise

def install_download(language,stage):
    manifest=json.loads((HERE/'setup-manifests.json').read_text());cache=USER/'.setup-downloads'
    if language in ('de','fr'):
        if language=='de':
            for shared in manifest['en'][:3]:extract_raw(download(shared,cache),shared,stage)
        pack=manifest[language];extract_zip(download(pack,cache),pack,stage,language=='de')
    elif language in ('en','es'):
        for pack in manifest['en'][:3] if language=='es' else manifest['en']:
            try:path=download(pack,cache)
            except InterruptedError:raise
            except (urllib.error.URLError,TimeoutError,ConnectionError):
                if pack not in manifest['en'][3:]:raise
                if (USER/'.opents-game-language').exists() and (USER/'.opents-game-language').read_text().strip()=='en':
                    for entry in pack['entries']:
                        movie=DATA/entry['name']
                        if movie.is_file() and movie.stat().st_size==entry['bytes']:shutil.copyfile(movie,stage/movie.name)
                status('Movie unavailable. Repeat English setup later to restore missing movies.')
                continue
            extract_raw(path,pack,stage)
        if language=='es':
            pack=manifest['es']|{'name':'spanish.rar'}
            path=next((p for p in (DATA/'traduccion_ts-client.rar',USER/'traduccion_ts-client.rar',cache/'spanish.rar') if p.is_file() and p.stat().st_size==pack['bytes']),None)
            if path:verify(path,pack)
            else:
                try:path=download(pack|{'url':retry(lambda:spanish_url(pack['page']))},cache)
                except InterruptedError:raise
                except (urllib.error.URLError,TimeoutError,ConnectionError,ValueError):
                    raise ValueError('Guarda traduccion_ts-client.rar en data y vuelve a elegir Espanol.')
            extract_spanish(path,pack,stage)
    else:raise ValueError('Choose English, German, French or Spanish')
    if not (stage/'TIBSUN.MIX').is_file():raise ValueError('Downloaded game is incomplete')
    commit_data(stage,language)

def worker(operation,value):
    USER.mkdir(parents=True,exist_ok=True)
    with (USER/'.setup.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        (USER/'.setup-cancel').unlink(missing_ok=True)
        try:
            global locale_code
            locale_code=value if operation=='SETUP_DOWNLOAD' else 'en'
            status('Preparing files...')
            with tempfile.TemporaryDirectory(prefix='.setup-stage-',dir=USER) as tmp:
                stage=Path(tmp)
                if operation=='SETUP_IMPORT':import_data(value,stage);commit_data(stage)
                elif operation=='SETUP_DOWNLOAD':install_download(value,stage)
                elif operation=='UPDATE_DOWNLOAD':stage_update()
                else:raise ValueError('Unknown setup job')
            status('Complete. Close and reopen the game.','complete')
        except Exception as error:
            status(str(error) if isinstance(error,(ValueError,InterruptedError)) else 'Operation failed; original files preserved. Check free space and network.','failed')

def start(operation,value):
    USER.mkdir(parents=True,exist_ok=True)
    # The worker holds the lock; do not overwrite progress for an active job.
    with (USER/'.setup.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return '!Another setup operation is running.'
        status('Starting...')
        fcntl.flock(lock,fcntl.LOCK_UN)
    command=[sys.executable,str(HERE/'opents-platform.py'),'--job',operation,value]
    if runner:=os.environ.get('OPENTS_LAB_PYTHON_RUNNER'):command.insert(0,runner)
    subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    return ''

def check_update():
    request=urllib.request.Request('https://api.github.com/repos/g0ump45/OpenTS-RISCV/releases/latest',headers={'User-Agent':'OpenTS-RISCV/1.2.0','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(request,timeout=5) as response:release=json.loads(response.read(65537))
    except urllib.error.HTTPError as error:
        if error.code==404:return 'No public stable RISC-V update is available.'
        raise
    if release.get('draft') or release.get('prerelease'):raise ValueError('No stable update available')
    match=re.fullmatch(r'v?(\d+)\.(\d+)(?:\.(\d+))?',release['tag_name'])
    if not match or tuple(map(int,match.groups("0")))<=BUILD_VERSION:return 'This build is up to date.'
    assets=[p for p in release['assets'] if p['name'].startswith('OpenTS-RISCV-') and p['name'].endswith('.zip') and not p['name'].endswith('-source.zip')]
    if len(assets)!=1:raise ValueError('Release has no unambiguous RISC-V update')
    item=assets[0];digest=item.get('digest','')
    if not re.fullmatch(r'sha256:[a-f0-9]{64}',digest) or not 0<item['size']<=64*1024*1024:raise ValueError('Update is missing a valid checksum or size')
    pending={'name':Path(item['name']).name,'url':item['browser_download_url'],'bytes':item['size'],'sha256':digest[7:]}
    if pending['name']!=item['name']:raise ValueError('Invalid update filename')
    atomic(USER/'.update-available.json',pending)
    return 'Update '+release['tag_name']+' available ('+str(item['size']//1024)+' KiB). Download only when ready to close the game.'

def stage_update():
    pending=json.loads((USER/'.update-available.json').read_text());path=download(pending,USER/'updates')
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if len(names)>500 or sum(i.file_size for i in archive.infolist())>128*1024*1024:raise ValueError('Update archive exceeds limits')
        for info in archive.infolist():
            name=info.filename;parts=PurePosixPath(name).parts
            if '\\' in name or name.startswith('/') or any(p in ('.','..') for p in parts) or ((info.external_attr>>16)&0o170000)==0o120000:raise ValueError('Unsafe update archive')
            if not (name.startswith('opents-riscv/') or re.fullmatch(r'OpenTS[^/]*\.sh',name) or name in ('README.md','AUDIO-TEST.txt')):raise ValueError('Unexpected update content')
            if '/data/' in name and not name.endswith('PLACE_GAME_DATA_HERE.txt'):raise ValueError('Updates must not replace game data')
            if any(p.lower() in ('saves','user','logs') for p in parts):raise ValueError('Updates must not replace user files')
        game=archive.read('opents-riscv/Game')
        if game[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(game[18:20],'little')!=243:raise ValueError('Update is not a RISC-V executable')
    atomic(USER/'.update-pending.json',pending)

def request(operation,value):
    if operation in ('SETUP_IMPORT','SETUP_DOWNLOAD','UPDATE_DOWNLOAD'):return start(operation,value)
    if operation=='SETUP_STATUS':
        try:
            state=json.loads((USER/'.setup-progress.json').read_text());return state['state']+'\n'+state['message']
        except FileNotFoundError:return 'idle\nNo setup operation is running.'
    if operation=='SETUP_CANCEL':(USER/'.setup-cancel').touch();return ''
    if operation=='LANGUAGE_SET':
        if value not in ('en','de','fr','es','ru'):raise ValueError('Unknown language')
        USER.mkdir(parents=True,exist_ok=True);(USER/'.opents-game-language').write_text(value+'\n');return 'Saved. Restart to apply; matching language data is required.'
    if operation=='UPDATE_CHECK':return check_update()
    if operation=='UPDATE_STARTUP_GET':return 'on' if (USER/'.update-on-startup').exists() else 'off'
    if operation=='UPDATE_STARTUP_SET':
        USER.mkdir(parents=True,exist_ok=True)
        if value=='on':(USER/'.update-on-startup').touch()
        else:(USER/'.update-on-startup').unlink(missing_ok=True)
        return ''
    raise ValueError('Unknown setup action')

def busy():
    USER.mkdir(parents=True,exist_ok=True)
    with (USER/'.setup.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);return False
        except BlockingIOError:return True

def apply_update(ports):
    marker=USER/'.update-pending.json'
    if not marker.exists():return
    if busy():raise ValueError('Wait for setup to finish before starting the game')
    ports=Path(ports).resolve();pending=json.loads(marker.read_text());archive=USER/'updates'/pending['name']
    if Path(pending['name']).name!=pending['name']:raise ValueError('Invalid pending update')
    verify(archive,pending)
    backup=USER/'updates'/('backup-'+str(int(time.time())));backup.mkdir(parents=True)
    installed=[];old=[]
    with tempfile.TemporaryDirectory(prefix='.update-stage-',dir=USER) as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                name=info.filename;parts=PurePosixPath(name).parts
                if info.is_dir() or '/data/' in name:continue
                if not parts or '\\' in name or name.startswith('/') or any(p in ('.','..') for p in parts) or ((info.external_attr>>16)&0o170000)==0o120000:raise ValueError('Unsafe update path')
                if not (name.startswith('opents-riscv/') or re.fullmatch(r'OpenTS[^/]*\.sh',name) or name in ('README.md','AUDIO-TEST.txt')):raise ValueError('Unexpected update path')
                target=(ports/name).resolve()
                if not target.is_relative_to(ports) or any(p.lower() in ('user','saves','logs') for p in parts):raise ValueError('Update may not replace user files')
                dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as source:copy_checked(source,dest,info.file_size,info.CRC)
        game=stage/'opents-riscv/Game'
        with game.open('rb') as stream:header=stream.read(20)
        if header[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(header[18:20],'little')!=243:raise ValueError('Not a RISC-V update')
        try:
            for file in sorted(stage.rglob('*')):
                if not file.is_file():continue
                name=file.relative_to(stage);target=ports/name
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists():
                    saved=backup/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved);old.append(name)
                temp=target.with_name('.update-'+target.name)
                try:
                    shutil.copyfile(file,temp);os.chmod(temp,0o755 if target.name=='Game' or target.suffix=='.sh' else 0o644);os.replace(temp,target)
                finally:temp.unlink(missing_ok=True)
                installed.append(name)
        except BaseException:
            for name in installed:
                if name in old:shutil.copy2(backup/name,ports/name)
                else:(ports/name).unlink(missing_ok=True)
            raise
    marker.unlink()
