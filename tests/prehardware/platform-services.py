"""Exercise real platform code with private synthetic files and self-owned peers."""
import importlib.util, sys, unittest, tempfile, json, zipfile, io, zlib
import socket, threading, struct, base64, hashlib, tarfile
from pathlib import Path
from unittest import mock

HERE=Path(__file__).resolve()
PACKAGING=Path(sys.argv.pop(1)) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else HERE.parents[2]/'packaging'
sys.path.insert(0,str(PACKAGING))
import opents_setup as setup
spec=importlib.util.spec_from_file_location('platform_helper',PACKAGING/'opents-platform.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

class Services(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        setup.USER=helper.USER=self.root/'user';setup.USER.mkdir();setup.DATA=self.root/'data';setup.DATA.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def test_import_policy_and_root_precedence(self):
        paths=['game/TIBSUN.MIX','game/RULES.INI','game/INI/rules.ini','game/MIX/multi.mix','game/SUN.INI','game/KEYBOARD.INI','game/save.sav','game/a.exe','game/SPAWN.INI']
        self.assertEqual(setup.plan(paths),{'TIBSUN.MIX':'game/TIBSUN.MIX','RULES.INI':'game/RULES.INI','MULTI.MIX':'game/MIX/multi.mix'})
        for bad in ['../a.mix','/a.mix','a/./b.mix','a/../b.mix','C:/a.mix']:
            with self.assertRaises(ValueError):setup.destination(bad)
        with self.assertRaises(ValueError):setup.plan(['a/TIBSUN.MIX','b/TIBSUN.MIX'])
    def test_import_zip_preserves_settings_saves_and_binary(self):
        for name in ['Game','SUN.INI','test.sav']:(setup.DATA/name).write_bytes(b'keep')
        source=self.root/'game.zip'
        with zipfile.ZipFile(source,'w') as z:
            for name in ['TIBSUN.MIX','RULES.INI','Game','SUN.INI','test.sav']:z.writestr('game/'+name,b'data')
        stage=self.root/'stage';stage.mkdir();setup.import_data(source,stage);setup.commit_data(stage)
        self.assertEqual((setup.DATA/'TIBSUN.MIX').read_bytes(),b'data')
        for name in ['Game','SUN.INI','test.sav']:self.assertEqual((setup.DATA/name).read_bytes(),b'keep')
    def test_import_rejects_traversal_and_symlink(self):
        source=self.root/'bad.zip'
        with zipfile.ZipFile(source,'w') as z:z.writestr('TIBSUN.MIX',b'good');z.writestr('../RULES.INI',b'bad')
        stage=self.root/'stage';stage.mkdir()
        with self.assertRaises(ValueError):setup.import_data(source,stage)
        with zipfile.ZipFile(source,'w') as z:
            i=zipfile.ZipInfo('TIBSUN.MIX');i.create_system=3;i.external_attr=0o120777<<16;z.writestr(i,'/etc/passwd')
        with self.assertRaises(ValueError):setup.import_data(source,stage)
    def test_commit_rolls_back_if_copy_fails(self):
        (setup.DATA/'TIBSUN.MIX').write_bytes(b'original');stage=self.root/'stage';stage.mkdir();(stage/'TIBSUN.MIX').write_bytes(b'new');(stage/'RULES.INI').write_bytes(b'new')
        real=setup.shutil.copyfile
        def copy(a,b,*args,**kwargs):
            if Path(b).name=='.opents-install-RULES.INI':raise OSError('fixture failure')
            return real(a,b,*args,**kwargs)
        with mock.patch.object(setup.shutil,'copyfile',side_effect=copy):
            with self.assertRaises(OSError):setup.commit_data(stage)
        self.assertEqual((setup.DATA/'TIBSUN.MIX').read_bytes(),b'original');self.assertFalse((setup.DATA/'RULES.INI').exists())
    def test_cancel_prevents_replacing_data(self):
        (setup.USER/'.setup-cancel').touch();stage=self.root/'stage';stage.mkdir();(stage/'TIBSUN.MIX').write_bytes(b'new')
        with self.assertRaises(InterruptedError):setup.commit_data(stage)
        self.assertFalse((setup.DATA/'TIBSUN.MIX').exists())
    def test_raw_lzma_offsets_crc_and_corruption(self):
        payload=b'pad'+b'asset'*20000
        packed=base64.b64decode('ADgYSL3tkM+sFZTLb3qt4xK0p5dJiVwE+P0g0F+z/896sF1auyCm8b5OQKP81Z5iOHOQw1zdBdHWKFGAiogGo2sU19G2VkN50YJUzH8mi2h6gJQ7E5Y0+THqA1gb//+WdgAA')
        file=self.root/'installer.exe';file.write_bytes(b'prefix'+packed)
        pack={'offset':6,'packed':len(packed),'properties':93,'dictionary':1<<20,'entries':[{'name':'TIBSUN.MIX','offset':3,'bytes':len(payload)-3,'crc':zlib.crc32(payload[3:])}]}
        stage=self.root/'stage';stage.mkdir();setup.extract_raw(file,pack,stage)
        self.assertEqual((stage/'TIBSUN.MIX').read_bytes(),payload[3:])
        with mock.patch.object(setup,'lzma',None):
            setup.extract_raw(file,pack,stage)
            self.assertEqual((stage/'TIBSUN.MIX').read_bytes(),payload[3:])
        pack['entries'][0]['crc']^=1
        with self.assertRaises(ValueError):setup.extract_raw(file,pack,stage)
    def test_sha_size_and_localized_zip(self):
        file=self.root/'data.zip';asset=b'private synthetic data'
        with zipfile.ZipFile(file,'w') as z:z.writestr('TIBSUN.MIX',asset)
        pack={'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'entries':[{'name':'TIBSUN.MIX','bytes':len(asset),'crc':zlib.crc32(asset)}]}
        setup.verify(file,pack);stage=self.root/'stage';stage.mkdir();setup.extract_zip(file,pack,stage)
        self.assertEqual((stage/'TIBSUN.MIX').read_bytes(),asset)
        pack['sha256']='0'*64
        with self.assertRaises(ValueError):setup.verify(file,pack)
    def test_libarchive_allowlist(self):
        file=self.root/'fixture.tar';payload=b'private fake movie'
        with tarfile.open(file,'w') as archive:
            entry=tarfile.TarInfo('MIX/movie.mix');entry.size=len(payload);archive.addfile(entry,io.BytesIO(payload))
            entry=tarfile.TarInfo('run.exe');entry.size=3;archive.addfile(entry,io.BytesIO(b'bad'))
        stage=self.root/'stage';stage.mkdir();setup.extract_spanish(file,{'entries':[{'path':'MIX/movie.mix','name':'MOVIE.MIX','bytes':len(payload)}]},stage)
        self.assertEqual([p.name for p in stage.iterdir()],['MOVIE.MIX'])
    def test_profiles_saved_guest_selection_and_no_key_in_list(self):
        with mock.patch.object(helper,'http',return_value={}):self.assertEqual(helper.profile_request('PROFILE_CREATE','Test Commander'),'')
        ident=helper.profile_request('PROFILE_ID','');self.assertEqual(len(ident),32)
        state=helper.profiles();key=state['saved'][ident]['key'];self.assertEqual(len(key),64)
        self.assertNotIn(key,helper.profile_request('PROFILE_LIST',''));self.assertEqual((helper.USER/'public-profiles.json').stat().st_mode&0o777,0o600)
        helper.profile_request('PROFILE_SELECT','');self.assertEqual(helper.profile_request('PROFILE_ID',''),'')
        helper.profile_request('PROFILE_SELECT',ident);self.assertEqual(helper.profile_request('PROFILE_SELECTED',''),'Test Commander')
    def test_room_filter_protocol_capacity_and_address(self):
        rooms=[{'id':'a'*32,'host':'relay','name':'Fixture','map':'G_CANYON','players':2,'capacity':8,'protocol':11}]
        fields=['GET','','','','','11','0','0']
        with mock.patch.object(helper,'http',return_value=rooms):self.assertIn('relay:'+'a'*32,helper.request(fields))
        fields[5]='10'
        with mock.patch.object(helper,'http',return_value=rooms):self.assertEqual(helper.request(fields),'')
    def test_report_is_a_local_draft(self):
        helper.request(['CHAT_REPORT','','','Fixture report','','0','0','0'])
        self.assertIn('Fixture report',(helper.USER/'chat-report.txt').read_text())
    def test_websocket_rejects_invalid_server_frames(self):
        self.assertIsNone(helper.ws_parse(b'\x82'))
        self.assertEqual(helper.ws_parse(b'\x82\x03abc')[:3],(True,2,b'abc'))
        for invalid in [b'\x82\x80',b'\xc2\x00',b'\x89\x7e\x00\x80',b'\x82\x7f'+struct.pack('!Q',65537)]:
            with self.assertRaises(ValueError):helper.ws_parse(invalid)
    def test_websocket_handshake_and_binary_roundtrip(self):
        local,parent=socket.socketpair();remote,server=socket.socketpair();errors=[]
        def fixture():
            try:
                data=b''
                while b'\r\n\r\n' not in data:data+=server.recv(4096)
                key=re_search(data,b'Sec-WebSocket-Key: ([^\r]+)')
                accept=base64.b64encode(hashlib.sha1(key+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())
                server.sendall(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+accept+b'\r\n\r\n'+b'\x81\x0a'+b'{"seat":0}')
                header=helper.recv_exact(server,2);n=header[1]&127;mask=helper.recv_exact(server,4);payload=helper.recv_exact(server,n)
                payload=bytes(c^mask[i%4] for i,c in enumerate(payload));self.assertEqual(payload,b'\x01\x00fixture')
                server.sendall(b'\x82\x09\x01\x00fixture')
            except BaseException as error:errors.append(error)
        class Context:
            def wrap_socket(self,stream,**kwargs):
                class Wrapped:
                    def __getattr__(self,name):return getattr(stream,name)
                    def pending(self):return 0
                return Wrapped()
        def run():
            try:helper.relay(local)
            except BaseException as error:
                if not isinstance(error,(EOFError,BrokenPipeError,ConnectionResetError)):errors.append(error)
        thread=threading.Thread(target=fixture,daemon=True);worker=threading.Thread(target=run,daemon=True)
        with mock.patch.object(helper.socket,'create_connection',return_value=remote),mock.patch.object(helper.ssl,'create_default_context',return_value=Context()):
            thread.start();worker.start();fields=b'I'+b'\0'.join([b'a'*32,b'b'*64,b'c'*64,b'host'])+b'\0';parent.sendall(struct.pack('!I',len(fields))+fields);parent.settimeout(5)
            n=struct.unpack('!I',helper.recv_exact(parent,4))[0];self.assertEqual(helper.recv_exact(parent,n),b'S0')
            message=b'B\x01\x00fixture';parent.sendall(struct.pack('!I',len(message))+message)
            n=struct.unpack('!I',helper.recv_exact(parent,4))[0];self.assertEqual(helper.recv_exact(parent,n),message)
            parent.close();thread.join(5);worker.join(5)
        local.close();remote.close();server.close();self.assertFalse(thread.is_alive() or worker.is_alive());self.assertEqual(errors,[])
    def test_update_install_preserves_data_and_saves(self):
        ports=self.root/'ports';(ports/'opents-riscv/data').mkdir(parents=True);(ports/'opents-riscv/Game').write_bytes(b'old');(ports/'opents-riscv/data/TIBSUN.MIX').write_bytes(b'keep');(setup.USER/'test.sav').write_bytes(b'keep')
        update=setup.USER/'updates';update.mkdir();file=update/'OpenTS-RISCV-test.zip';header=bytearray(32);header[:6]=b'\x7fELF\x02\x01';header[18:20]=(243).to_bytes(2,'little')
        with zipfile.ZipFile(file,'w') as z:z.writestr('opents-riscv/Game',header);z.writestr('OpenTS-RISCV.sh','#!/bin/sh\n')
        pending={'name':file.name,'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()};setup.atomic(setup.USER/'.update-pending.json',pending)
        setup.apply_update(ports);self.assertEqual((ports/'opents-riscv/Game').read_bytes(),header);self.assertEqual((ports/'opents-riscv/data/TIBSUN.MIX').read_bytes(),b'keep');self.assertEqual((setup.USER/'test.sav').read_bytes(),b'keep')
        self.assertTrue((ports/'opents-riscv/Game').stat().st_mode&0o111)

def re_search(data,pattern):
    import re
    return re.search(pattern,data)[1]
if __name__=='__main__':unittest.main(verbosity=2)
