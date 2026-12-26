#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Batocera services. No shell commands and no bundled game assets."""
import base64, hashlib, json, os, re, select, socket, ssl, struct, sys, time
import urllib.request, urllib.error
from pathlib import Path

DEFAULT_RELAY = 'https://opents-a-game-relay.g0ump45digital.workers.dev'
USER = Path(os.environ.get('OPENTS_USER_DIR', '/userdata/saves/opents-riscv'))
MAX_RESPONSE = 65536

def origin():
    value = os.environ.get('OPENTS_RELAY_URL', DEFAULT_RELAY)
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?', value):
        raise ValueError('Invalid HTTPS service origin')
    return value

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('Unexpected service redirect')

def http(url, method='GET', body=None, token=''):
    if not url.startswith('https://'): raise ValueError('HTTPS is required')
    headers = {'User-Agent': 'OpenTS-RISCV/Android-parity'}
    if token: headers['Authorization'] = 'Bearer ' + token
    data = None
    if body is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=5) as response:
        raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE: raise ValueError('Service response is too large')
        return json.loads(raw) if raw else None

def display(value):
    return ''.join(c if 32 <= ord(c) <= 126 else ' ' for c in str(value))

def private_json(name, value):
    USER.mkdir(parents=True, exist_ok=True)
    temp = USER/(name+'.tmp')
    fd = os.open(temp, os.O_WRONLY|os.O_CREAT|os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(value, stream); stream.flush(); os.fsync(stream.fileno())
    os.chmod(temp, 0o600); os.replace(temp, USER/name)

def profiles():
    try:
        value = json.loads((USER/'public-profiles.json').read_text())
        assert isinstance(value, dict) and isinstance(value.get('saved'), dict)
        return value
    except FileNotFoundError: return {'selected': '', 'saved': {}}

def profile_request(operation, name):
    saved = profiles(); selected = saved.get('selected', '')
    account = saved['saved'].get(selected, {})
    if operation == 'PROFILE_ID': return selected
    if operation == 'PROFILE_SELECTED': return account.get('name', '')
    if operation == 'PROFILE_LIST':
        return ''.join(i+'\t'+display(p['name'])+'\n' for i,p in saved['saved'].items())
    if operation == 'PROFILE_SELECT':
        if name and name not in saved['saved']: raise ValueError('Unknown saved profile')
        saved['selected'] = name; private_json('public-profiles.json', saved); return ''
    create = operation == 'PROFILE_CREATE'; update = create or operation == 'PROFILE_SAVE'
    lookup = operation == 'PROFILE_LOOKUP'
    ident = name if lookup else os.urandom(16).hex() if create else selected
    if not re.fullmatch('[a-f0-9]{32}', ident): return '!No public profile selected.'
    key = os.urandom(32).hex() if create else account.get('key', '')
    if update and not re.fullmatch('[a-f0-9]{64}', key): return '!No profile key.'
    if update and (not name.strip() or len(name) > 23): return '!Use a name of 1-23 characters.'
    value = http(origin()+'/profiles/'+ident, 'PUT' if update else 'GET', {'name':name} if update else None, key if update else '')
    if update:
        saved['saved'][ident] = {'key':key, 'name':name.strip()};saved['selected']=ident
        private_json('public-profiles.json', saved);return ''
    if not lookup:
        saved['saved'][ident]['name'] = value['name']; private_json('public-profiles.json', saved)
    lines = [display(value['name']), 'ID '+ident]
    for section in ['outcomes','exits']:
        stats = value.get(section, {})
        lines.extend('  '.join(display(k)+': '+str(v) for k,v in list(stats.items())[i:i+3]) for i in range(0,len(stats),3))
    activity = value.get('activity')
    if activity: lines.append('Last 7 days: '+str(activity.get('matches',0))+' matches / '+str(activity.get('active_profiles',0))+' active profiles')
    for match in value.get('history', []):
        lines += [time.strftime('%Y-%m-%d',time.gmtime(match['finished_at']))+' / '+display(match['map']), display(match['outcome'])+' / '+display(match['exit_reason'])]
        players = display(match.get('players') or '')
        lines.extend(players[i:i+55] for i in range(0,len(players),55))
    return '\n'.join(lines)

def request(fields):
    method, ident, token, name, map_name, protocol, players, capacity = fields
    if method.startswith('PROFILE_'): return profile_request(method, name)
    if method == 'CHAT_REPORT':
        # A local draft only. Sending is always the player's action.
        USER.mkdir(parents=True, exist_ok=True)
        (USER/'chat-report.txt').write_text('OpenTS-RISCV chat report\n\n'+name)
        return ''
    if method == 'PUBLIC_IP':
        with urllib.request.urlopen('https://api.ipify.org',timeout=5) as response:
            ip = response.read(64).decode().strip()
        socket.inet_pton(socket.AF_INET, ip); return ip
    if method == 'GET':
        rooms = http(origin()+'/rooms'); result=[]
        for room in rooms:
            count, maximum = room['players'],room['capacity'];host=room['host']
            if room['protocol'] != int(protocol) or not 1 <= count < maximum <= 8: continue
            if host == 'relay' and re.fullmatch('[a-f0-9]{32}',room['id']): host='relay:'+room['id']
            else:
                try: socket.inet_pton(socket.AF_INET,host)
                except (OSError,TypeError): continue
            result.append(host+'\t'+display(room['name'])+' / '+display(room['map'])+' ('+str(count)+'/'+str(maximum)+')')
        return '\n'.join(result)
    if method in ('PUT','DELETE'):
        if not re.fullmatch('[a-f0-9]{32}',ident) or not re.fullmatch('[a-f0-9]{64}',token): raise ValueError('Invalid room details')
        body={'name':name,'map':map_name,'protocol':int(protocol),'players':int(players),'capacity':int(capacity)} if method=='PUT' else None
        http(origin()+'/rooms/'+ident,method,body,token);return ''
    if method.startswith('SETUP_') or method.startswith('UPDATE_') or method.startswith('LANGUAGE_'):
        return setup_request(method,name)
    raise ValueError('Unknown platform request')

def recv_exact(stream, count):
    result=b''
    while len(result)<count:
        data=stream.recv(count-len(result))
        if not data: raise EOFError()
        result+=data
    return result

def ws_frame(payload, opcode=2):
    if len(payload)>65536: raise ValueError('WebSocket message too large')
    mask=os.urandom(4);n=len(payload)
    header=bytes([0x80|opcode,0x80|n]) if n<126 else bytes([0x80|opcode,0xfe])+struct.pack('!H',n) if n<65536 else bytes([0x80|opcode,0xff])+struct.pack('!Q',n)
    return header+mask+bytes(c^mask[i%4] for i,c in enumerate(payload))

def ws_parse(buffer):
    if len(buffer)<2:return None
    flags,n=buffer[0],buffer[1];masked=bool(n&128);n&=127;offset=2
    if flags&0x70 or masked: raise ValueError('Invalid server WebSocket frame')
    if n==126:
        if len(buffer)<4:return None
        n=struct.unpack('!H',buffer[2:4])[0];offset=4
    elif n==127:
        if len(buffer)<10:return None
        n=struct.unpack('!Q',buffer[2:10])[0];offset=10
    if n>65536 or ((flags&15)>=8 and (not flags&128 or n>125)):raise ValueError('Invalid frame length')
    if len(buffer)<offset+n:return None
    return bool(flags&128),flags&15,buffer[offset:offset+n],offset+n

def relay(local):
    n=struct.unpack('!I',recv_exact(local,4))[0]
    if n>1024:raise ValueError('Invalid relay initialization')
    fields=recv_exact(local,n)
    if fields[:1]!=b'I':raise ValueError('Missing relay initialization')
    room,token,key,role=fields[1:].decode().rstrip('\0').split('\0')
    if not re.fullmatch('[a-f0-9]{32}',room) or not re.fullmatch('[a-f0-9]{64}',token) or not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid relay details')
    from urllib.parse import urlsplit
    uri=urlsplit(origin());host=uri.hostname;port=uri.port or 443
    remote=ssl.create_default_context().wrap_socket(socket.create_connection((host,port),timeout=5),server_hostname=host)
    nonce=base64.b64encode(os.urandom(16)).decode()
    headers=f'GET /relay/{room} HTTP/1.1\r\nHost: {uri.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {nonce}\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer {token}\r\n'
    if role=='host':headers+=f'X-Relay-Role: host\r\nX-Relay-Join-Key: {key}\r\n'
    remote.sendall((headers+'\r\n').encode());response=b''
    while b'\r\n\r\n' not in response:
        response+=remote.recv(4096)
        if len(response)>16384:raise ValueError('Oversized WebSocket handshake')
    head,network=response.split(b'\r\n\r\n',1)
    lines=head.decode('iso-8859-1').split('\r\n');values={key.lower():value for key,value in (line.split(':',1) for line in lines[1:] if ':' in line)}
    expected=base64.b64encode(hashlib.sha1((nonce+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
    if lines[0].split()[1]!='101' or values.get('sec-websocket-accept','').strip()!=expected:raise ValueError('WebSocket handshake rejected')
    local.setblocking(False);remote.setblocking(False)
    incoming=b'';to_remote=b'';to_local=b'';assigned=-1;last_ping=time.monotonic();fragment=b'';fragment_type=0
    while True:
        while True:
            item=ws_parse(network)
            if item is None:break
            final,opcode,payload,used=item;network=network[used:]
            if opcode==8:return
            if opcode==9:to_remote+=ws_frame(payload,10);continue
            if opcode==10:continue
            if opcode==0:
                if not fragment_type:raise ValueError('Unexpected continuation')
                fragment+=payload
                if len(fragment)>65536:raise ValueError('Message too large')
                if not final:continue
                opcode,payload=fragment_type,fragment;fragment_type=0;fragment=b''
            elif opcode not in (1,2) or fragment_type:raise ValueError('Invalid WebSocket opcode')
            elif not final:fragment_type=opcode;fragment=payload;continue
            if opcode==1 and assigned<0:
                assigned=json.loads(payload)['seat']
                if type(assigned)!=int or not 0<=assigned<8:raise ValueError('Invalid seat')
                message=b'S'+str(assigned).encode();to_local+=struct.pack('!I',len(message))+message
            elif opcode==2 and 3<=len(payload)<=1402 and payload[0]<8 and payload[0]!=assigned and payload[1]<2:
                message=b'B'+payload;to_local+=struct.pack('!I',len(message))+message
                if len(to_local)>1024*1024:raise ValueError('Relay receive queue full')
        while len(incoming)>=4:
            n=struct.unpack('!I',incoming[:4])[0]
            if n>4096:raise ValueError('Invalid local packet')
            if len(incoming)<n+4:break
            message=incoming[4:4+n];incoming=incoming[4+n:]
            if message[:1]==b'B' and 4<=len(message)<=1403 and message[1]<8 and message[2]<2:to_remote+=ws_frame(message[1:])
            elif message[:1]==b'M':
                event,a,b=message[1:].decode().rstrip('\0').split('\0');data={'type':event}
                if event=='started':
                    saved=profiles();ident=saved.get('selected','');account=saved['saved'].get(ident,{})
                    data.update(map=a,spectator=b=='yes',profile=ident,profileKey=account.get('key',''))
                elif event=='result':data.update(outcome=a,reason=b)
                else:raise ValueError('Invalid match event')
                to_remote+=ws_frame(json.dumps(data).encode(),1)
            if len(to_remote)>128*1024:raise ValueError('Relay send queue full')
        if time.monotonic()-last_ping>=20:to_remote+=ws_frame(b'',9);last_ping=time.monotonic()
        readers=[local,remote];writers=([local] if to_local else [])+([remote] if to_remote else [])
        readable,writable,_=select.select(readers,writers,[],.1)
        if remote.pending():readable=list(set(readable+[remote]))
        for stream in readable:
            try:data=stream.recv(8192)
            except (BlockingIOError,ssl.SSLWantReadError):continue
            if not data:return
            if stream is local:incoming+=data
            else:network+=data
        for stream in writable:
            try:
                if stream is local:to_local=to_local[stream.send(to_local):]
                else:to_remote=to_remote[stream.send(to_remote):]
            except (BlockingIOError,ssl.SSLWantWriteError,ssl.SSLWantReadError):pass

def setup_request(method,name):
    import opents_setup
    return opents_setup.request(method,name)

def main():
    try:
        if sys.argv[1:] == ['--request']:
            data=sys.stdin.buffer.read(16385)
            if len(data)>16384:raise ValueError('Request too large')
            fields=data.decode().split('\0')
            if fields[-1]=='':fields.pop()
            if len(fields)!=8:raise ValueError('Invalid request')
            print(request(fields),end='')
        elif len(sys.argv)==4 and sys.argv[1]=='--job':
            import opents_setup
            opents_setup.worker(sys.argv[2],sys.argv[3])
        elif len(sys.argv)==3 and sys.argv[1]=='--apply-update':
            import opents_setup
            if opents_setup.busy():raise ValueError('Game-data setup is still running; wait before launching.')
            opents_setup.apply_update(sys.argv[2])
        elif sys.argv[1:] == ['--setup']:
            import opents_setup
            if opents_setup.busy():raise ValueError('A setup operation is already running.')
            print('OpenTS-RISCV game-data setup. Saves, settings and executables are excluded.')
            choice=input('Type import, download, language or cancel: ').strip().lower()
            if choice=='import':opents_setup.worker('SETUP_IMPORT',input('Game folder or ZIP path: ').strip())
            elif choice=='download':
                language=input('Language (en/de/fr/es): ').strip()
                if input('Download and install several GB of game data? Type yes: ').strip()=='yes':opents_setup.worker('SETUP_DOWNLOAD',language)
            elif choice=='language':print(opents_setup.request('LANGUAGE_SET',input('Language (en/de/fr/es): ').strip()))
            elif choice!='cancel':raise ValueError('Unknown setup choice')
            print(opents_setup.request('SETUP_STATUS',''))
        elif sys.argv[1:] == ['--relay']:
            relay(socket.socket(fileno=os.dup(0)))
        else:raise ValueError('Unknown helper mode')
    except Exception as error:
        if sys.argv[1:] == ['--request']:
            # Do not print request data, bearer tokens or profile keys.
            if isinstance(error,urllib.error.HTTPError):print('!Service returned HTTP '+str(error.code)+'.',end='')
            elif isinstance(error,ValueError):print('!'+str(error),end='')
            else:print('!Could not complete the platform request. Check the connection and retry.',end='')
        else:print('Platform relay stopped ('+type(error).__name__+').',file=sys.stderr)
        return 1
    return 0
if __name__=='__main__':sys.exit(main())
