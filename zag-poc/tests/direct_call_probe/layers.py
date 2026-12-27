"""Same-program protected control: stacked RGB transforms, not ZagKit throughput."""
import csv
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

base, candidate, out = [Path(s).resolve() for s in sys.argv[1:4]]
out.mkdir()
src=Path(__file__).resolve().parent
for name,driver in (('base',base),('reg',candidate)):
    subprocess.run([driver,src/'layers.zag',out/name,'owned'],check=True,timeout=40)
for name,flags in (('cpp',[]),('cpp-call',['-DKEEP_CALL'])):
    subprocess.run(['g++','-std=c++20','-O3','-march=native','-static',*flags,src/'layers.cpp','-o',out/name],check=True,timeout=45)
checks={}
for seed in (1,2,3):
    s=seed
    total=0
    for i in range(250000):
        s=(s*25173+13849)&65535
        r=s&255; g=(s//256)&255; b=(r*g+seed)&255
        for k in range(12):
            r,g,b=(r*9+k)&255,(g*g+r*3+17)&255,(b*(g+7)-seed+131)&255
        total+=r*65536+g*256+b
    checks[seed]=str(total)
rng=random.Random(8127)
samples=[]
for j in range(13):
    seed=1+(j%3)
    order=['base','reg','cpp','cpp-call']
    rng.shuffle(order)
    for name in order:
        start=time.monotonic()
        result=subprocess.check_output([out/name,*(['x']*(seed-1))],text=True,timeout=10).strip()
        assert result==checks[seed], (seed,name,result,checks[seed])
        samples.append((j,seed,name,result,time.monotonic()-start))
with (out/'layers.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('iteration','seed','mode','checksum','wall_s'))
    w.writerows(samples)
for name in ('base','reg','cpp','cpp-call'):
    print(name,statistics.median(s[4] for s in samples if s[2]==name))
