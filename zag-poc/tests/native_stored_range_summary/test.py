from pathlib import Path
from statistics import median
import csv
import json
import os
import random
import struct
import subprocess
import sys
import zlib

out, cpu = Path(sys.argv[1]).resolve(),int(sys.argv[2])
os.sched_setaffinity(0,{cpu})
def run(bin, mode, file, role, *args):
    r=subprocess.run([out/(b if b in ('c17','cpp20') else 'probe-new'),mode,file,str(role),*map(str,args)],check=True,capture_output=True,timeout=35)
    assert not r.stderr
    return [int(n) for n in r.stdout[:-1].split(b'|')] if r.stdout else []

def oracle(src):
    blocks=[src[i:i+65535] for i in range(0,len(src),65535)] or [b'']
    z=b'\x78\x01'+b''.join(struct.pack('<BHH',i==len(blocks)-1,len(b),len(b)^65535)+b
         for i,b in enumerate(blocks))+struct.pack('>I',zlib.adler32(src)&0xffffffff)
    assert zlib.decompress(z)==src
    return z

rng=random.Random(8123)
sizes=(0,1,15,16,17,127,4096,5551,5552,65520,65521,65534,65535,65536,65537,131069,131070,131071,262141,2097155)
cases={f'random-{n}':rng.randbytes(n) for n in sizes}
for n in (65535,65536,131071,262141):
    cases[f'ff-{n}']=b'\xff'*n
    cases[f'zero-{n}']=b'\x00'*n
for n in range(33):
    for pos in (0,n-1):
        x=bytearray(n)
        if n:x[pos]=255
        cases[f'position-{n}-{pos}']=bytes(x)
probes={k:r for k,r in {'random-16':1024,'random-65535':60,'random-262141':15,'random-2097155':3}.items()}
bins=('checked','span','chunk','c17','cpp20')
def role_for(b,r): return r-2 if b in ('c17','cpp20') else r+2*bins.index(b)
receipt=[]; table=[]
for label,data in cases.items():
    f=out/'input'; f.write_bytes(data)
    wire=oracle(data)
    payload=out/'wire'
    result=[]
    for b in bins:
        for role in (2,3):
            if payload.exists():payload.unlink()
            m=run(b,'verify',f,role_for(b,role),payload)
            assert payload.read_bytes()==wire,(label,b,role)
            if b in ('c17','cpp20'):continue
            assert len(m)==6 and m[:3]==[1,len(wire),len(wire)] and m[4]==0 and m[5]>0,(label,b,role,m)
            result.append(m)
    assert all(m==result[0] for m in result),(label,result)
    receipt.append(dict(fixture=label,bytes=len(data),state=result[0]))
    if label not in probes or '--verify-only' in sys.argv:continue
    reps=probes[label]
    n=len(data)
    assert n>0
    expect=sum(len(wire)+wire[7+(i*7919)%n]+wire[-1] for i in range(reps))
    # 20 round-robin and reversed blocks, counterbalanced over ten roles.
    order=[(b,r) for b in bins for r in (2,3)]
    random.Random(2316).shuffle(order)
    for block in range(20):
        seq=order if block<10 else order[::-1]
        shift=block%10
        for b,r in seq[shift:]+seq[:shift]:
            m=run(b,'bench',f,role_for(b,r),reps,max(2,reps//5))
            assert m[0]>0 and m[1]>0 and m[2]==expect,(m,expect)
            if b not in ('c17','cpp20'):assert m[3:]==[result[0][5]*reps,0],m
            table.append([label,block,b,r,reps,*m[:3]])
(out/'verified.json').write_text(json.dumps(receipt,indent=2)+'\n')
if table:
    with (out/'paired.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['name','block','binary','role','reps','wall_ns','cpu_ns','tally'],*table])
    times={(name,j,b,r):t for name,j,b,r,_,_,t,_ in table}
    for n,reps in probes.items():
        print(n)
        for role in (2,3):
            base=[times[n,j,'checked',role] for j in range(20)]
            vals=[]
            for b in bins:
                t=[times[n,j,b,role] for j in range(20)]
                q=sorted(x/y for x,y in zip(t,base))
                vals.append((b,round(median(t)/reps/1e6,5),round(median(q),4),sum(v<1 for v in q),round(q[15],4)))
            print(role,vals)
print(len(cases),'fixtures x',len(bins)*2,'role/binary pairs;',len(table),'timings')
