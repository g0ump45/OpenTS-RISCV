import subprocess,time,selectors,json,os
from pathlib import Path
p=Path(__file__).resolve().parents[1]
process=subprocess.Popen(['gdb-multiarch','--nx','--quiet','--interpreter=mi2'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ)
token=0;buffer=b''
with (p/'.local/movie-profile-mi.log').open('w') as log:
    def read_until(predicate,timeout=15):
        global buffer
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if b'\n' not in buffer:
                if not selector.select(max(.01,end-time.monotonic())):continue
                chunk=os.read(process.stdout.fileno(),8192)
                if not chunk:raise RuntimeError('GDB exited')
                buffer+=chunk
                continue
            line,buffer=buffer.split(b'\n',1);line=line.decode(errors='replace')+'\n'
            log.write(line);log.flush()
            if predicate(line):return line
        raise TimeoutError('Debugger response timeout')
    def send(command):
        global token
        token+=1;process.stdin.write((str(token)+command+'\n').encode());process.stdin.flush()
        return read_until(lambda line:line.startswith(str(token)+'^'))
    send('-gdb-set mi-async on')
    send('-gdb-set auto-load python-scripts off')
    send('-gdb-set sysroot /opt/opents-riscv-20261130/batocera44/rootfs')
    send('-file-exec-and-symbols /opt/opents-riscv-parity-20261205/source/build-riscv64/bin/Game')
    send('-target-select remote :12349')
    for i in range(1):
        log.write('\nSAMPLE '+str(i)+'\n');log.flush()
        send('-exec-continue');time.sleep(2)
        send('-exec-interrupt --all')
        read_until(lambda line:line.startswith('*stopped'))
        send('-stack-list-frames 0 7')
        send('-data-read-memory-bytes &AndroidControls 24')
        print('sample',i,flush=True)
    send('-target-detach');send('-gdb-exit')
process.wait(timeout=5)
