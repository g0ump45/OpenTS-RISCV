"""Sample a lab-only QEMU GDB stub; no executable/source changes."""
import os,signal,subprocess,threading,time
from pathlib import Path
p=Path(__file__).resolve().parents[1]
game='/opt/opents-riscv-parity-20261205/source/build-riscv64/bin/Game'
root='/opt/opents-riscv-20261130/batocera44/rootfs'
with (p/'.local/movie-profile.log').open('w') as log:
    for i in range(14):
        command=['gdb-multiarch','-q','-batch',game,'-ex','set pagination off','-ex','set sysroot '+root,'-ex','target remote :12349','-ex','continue','-ex','bt 8','-ex','x/6wx &AndroidControls','-ex','detach']
        log.write('\nSAMPLE '+str(i)+'\n');log.flush()
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        timer=threading.Timer(4,lambda:process.send_signal(signal.SIGINT) if process.poll() is None else None);timer.start()
        try:process.wait(timeout=12)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGTERM);process.wait()
        finally:timer.cancel()
        print('sample',i,'exit',process.returncode,flush=True)
        time.sleep(.2)
