"""Try a focused compiler-on-compiler A/B. No promotion or self-host claim."""
import csv
import hashlib
import os
from pathlib import Path
import sys
import time
import subprocess

baseline,candidate,out=map(lambda p: Path(p).resolve(),sys.argv[1:4])
out.mkdir()
root=Path(__file__).resolve().parents[2]
source='selfhost/native/packed_helper_probe.zag'
smoke=out/'smoke.zag'
smoke.write_text('fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n')
rounds=int(sys.argv[4]) if len(sys.argv)>4 else 3
rows=[]
for i in range(rounds):
    order=[('baseline',baseline),('candidate',candidate)]
    if i%2: order.reverse()
    reference=None
    for name,driver in order:
        prefix=out/f'{i+1}-{name}'
        elf=prefix.with_suffix('.elf')
        code=prefix.with_suffix('.bin')
        cmd=['timeout','900',driver,source,elf,'owned']
        start=time.perf_counter()
        p=subprocess.Popen(cmd,cwd=root)
        _,status,usage=os.wait4(p.pid,0)
        p.returncode=os.waitstatus_to_exitcode(status)
        wall=time.perf_counter()-start
        if p.returncode != 0: raise subprocess.CalledProcessError(p.returncode,cmd)
        subprocess.run([elf,smoke,'r',code],cwd=out,check=True,timeout=60)
        raw=code.read_bytes()
        if not raw or (reference is not None and reference!=raw):
            raise RuntimeError('compiler output parity failed')
        reference=raw
        rows.append((i+1,name,wall,usage.ru_utime,usage.ru_stime,usage.ru_maxrss,
                     elf.stat().st_size,hashlib.sha256(raw).hexdigest()))
        print(rows[-1],flush=True)
        with (out/'results.csv').open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('round','mode','seconds','user_s','sys_s','max_rss_kib','elf_bytes','smoke_sha256'))
            writer.writerows(rows)
