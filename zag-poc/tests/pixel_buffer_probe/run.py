"""Compare every output byte to a scalar oracle before recording timing."""
import csv
import os
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

zag,cpp,packed,out=[Path(x).resolve() for x in sys.argv[1:5]]
out.mkdir()
engines={'zag':zag,'cpp':cpp,'packed':packed}
if len(sys.argv)>5:
    names=os.getenv('PIXEL_EXTRA_MODES','zag_preinline,zag_summary,cpp_summary,packed_deferred')
    for label,arg in zip(names.split(','),sys.argv[5:],strict=False):
        engines[label]=Path(arg).resolve()
if 'zag_packed_round' in engines:
    engines['zag_forced_scalar']=engines['zag_packed_round']
rng=random.Random(72139)
def ref(src, rounds, held):
    body=bytearray(src)
    n=len(src)//4
    for i in range(n):
        r,g,b,a=(src[j*n+i] for j in range(4))
        for k in range(rounds):
            r,g,b=(r*9+k)%256,(g*g+r*3+17)%256,(b*(g+7)-a+131)%256
        if held:
            r=min(r+2*g,255)
            if b>=128:b=b//2+17
        body[i]=r;body[n+i]=g;body[2*n+i]=b
    return bytes(body)

def check(engine, path, dest, rounds, flag, expect, scalar=False):
    start=time.monotonic()
    subprocess.run([engine,path,dest,str(rounds),str(flag)],check=True,timeout=20,capture_output=True,env={**os.environ, "ZAG_TEST_SCALAR":"1"} if scalar else None)
    elapsed=time.monotonic()-start
    assert dest.read_bytes()==expect,(engine,path,rounds,flag)
    return elapsed

path=out/'input'
dest=out/'output'
cases=0
# Every vector-tail length, zeros, extrema, distinct seeded input and
# stage-order sensitivity. Alpha stays byte-identical as an output channel.
for n in [*range(34),63,64,65,129]:
    for stages in (0,1,12,31):
        inp=rng.randbytes(n*4) if stages!=0 else bytes([0,255]*(n*2))
        path.write_bytes(inp)
        for enabled in (False,True):
            expect=ref(inp,stages,enabled)
            if enabled and n>=63: assert expect!=ref(inp,stages,False)
            for label,engine in engines.items():check(engine,path,dest,stages,int(enabled),expect,label=="zag_forced_scalar")
            cases+=1
# A permutation spectrum covers all (r,g) keys at once; deliberately
# nonconstant b and alpha catch a shortcut that forgets either coefficient.
if 'zag_summary' in engines or 'zag_packed_round' in engines:
    keys=range(65536)
    allkeys=[bytes(k>>8 for k in keys),bytes(k&255 for k in keys)]
    vals=[bytes((k*11+(k>>8)*3)%256 for k in keys),
          bytes((k*7+(k>>8)*17+23)%256 for k in keys)]
    for seed in (0,1):
        inp=b''.join(allkeys+[vals[seed],vals[1-seed]])
        path.write_bytes(inp)
        for stages, flag in ((2,0),(12,0),(12,1),(64,1)):
            expect=ref(inp,stages,flag)
            for label,engine in engines.items():check(engine,path,dest,stages,flag,expect,label=="zag_forced_scalar")
            cases+=1
bad=out/'bad'
bad.write_bytes(b'ABC')
for engine in engines.values():
    badout=out/'rejected'
    assert subprocess.run([engine,bad,badout,'12','1'],timeout=10).returncode==2 and not badout.exists()
# Validate exact byte buffers, including alpha, after every timed sample.
rows=[]
sizes=[('wide',262147),('short',16391)]
if 'zag_summary' in engines or 'zag_packed_round' in engines: sizes.append(('large',1048579))
timed_held=int(os.getenv("PIXEL_TIMED_HELD","1"))
for label,n in sizes:
    src=rng.randbytes(n*4);path.write_bytes(src)
    expect=ref(src,12,timed_held)
    for j in range(13):
        order=list(engines)
        rng.shuffle(order)
        for mode in order:
            seconds=check(engines[mode],path,dest,12,timed_held,expect,mode=="zag_forced_scalar")
            rows.append((label,n,j,mode,seconds))
with (out/'timings.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('case','pixels','trial','mode','seconds'))
    w.writerows(rows)
print(f'PASS {cases} byte-oracle cases per executable, malformed input, {len(rows)} timed exact outputs')
for label,_ in sizes:
    for mode in engines:
        print(label,mode,statistics.median(row[4] for row in rows if row[0]==label and row[3]==mode))
