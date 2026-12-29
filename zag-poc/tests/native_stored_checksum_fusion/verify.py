from pathlib import Path
from hashlib import sha256
from statistics import median
import csv
import json
import os
import random
import struct
import subprocess
import sys
import zlib

output, cpu = Path(sys.argv[1]).resolve(), int(sys.argv[2])
assert cpu in os.sched_getaffinity(0)
os.sched_setaffinity(0, {cpu})
executables = {x:output/x for x in ('probe','c17','cpp20')}
roles = {**{k:('probe',str(i)) for i,k in enumerate(('stock','bulk','twopass','fused'))},
         'c17-two':('c17','0'),'c17-fused':('c17','1'),'cpp20-two':('cpp20','0'),'cpp20-fused':('cpp20','1')}
def call(role, mode, file, *args):
    exe, index = roles[role]
    r = subprocess.run([executables[exe], mode, file, index, *map(str,args)],
                       capture_output=True,check=True,timeout=30)
    assert not r.stderr, r.stderr
    return list(map(int,r.stdout[:-1].split(b'|'))) if r.stdout else []

def oracle(src):
    blocks = [src[i:i+65535] for i in range(0,len(src),65535)] or [b'']
    z = b'\x78\x01'+b''.join(struct.pack('<BHH',i==len(blocks)-1,len(b),len(b)^65535)+b
         for i,b in enumerate(blocks))+struct.pack('>I',zlib.adler32(src)&0xffffffff)
    assert zlib.decompress(z) == src
    return z
rng=random.Random(81363)
cases={f'boundary-{n}':(bytes(range(256))*((n+255)//256))[:n]
       for n in (0,1,15,16,17,5551,5552,5553,65520,65521,65522,65534,65535,65536,65537,131070,131071,524288)}
cases.update({f'{kind}-{n}':rng.randbytes(n) if kind=='random' else bytes([255 if kind=='ff' else 0])*n
    for kind,n in [('ff',65535),('ff',262141),('zero',131071),('random',262141),('random',2097155)]})
evidence=[]
conditions={'boundary-16':512,'boundary-65535':30,'random-262141':12,'random-2097155':3}
timing=[]
for name,src in cases.items():
    fixture=output/'fixture'; fixture.write_bytes(src)
    file=output/'wire'; expected=oracle(src); measurements={}
    for role in roles:
        if file.exists(): file.unlink()
        measurements[role]=call(role,'verify',fixture,file)
        assert file.read_bytes()==expected,(name,role)
    stock=measurements['stock']
    assert stock[:3]==[1,len(expected),len(expected)] and stock[4]==0 and stock[5]>0,(name,stock)
    assert all(measurements[r]==stock for r in ('bulk','twopass','fused')),(name,measurements)
    evidence.append(dict(name=name,length=len(src),wire_sha256=sha256(expected).hexdigest(),state=stock))
    if name not in conditions or '--verify-only' in sys.argv: continue
    reps=conditions[name]
    tally=sum(len(expected)+expected[7+((i*7919)%len(src)) if src else 0]+expected[-1] for i in range(reps))
    # Rotated/reversed blocks, each algorithm measured once per block.
    order=list(roles); random.Random(391).shuffle(order)
    for block in range(16):
        seq=order if block<8 else order[::-1]
        shift=block%8; seq=seq[shift:]+seq[:shift]
        for role in seq:
            result=call(role,'bench',fixture,reps,max(2,reps//5))
            assert result[0]>0 and result[1]>0 and result[2]==tally,(name,role,result)
            if roles[role][0]=='probe': assert result[3:]==[stock[5]*reps,0],(role,result)
            timing.append([name,block,role,reps,*result[:3]])
(output/'verify.json').write_text(json.dumps(evidence,indent=2)+'\n')
if timing:
    with (output/'paired.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['name','block','role','reps','wall_ns','cpu_ns','tally'],*timing])
    lookup={(n,b,role):t for n,b,role,_,_,t,_ in timing}
    for name in conditions:
        vals={r:[lookup[name,b,r] for b in range(16)] for r in roles}
        print(name, 'CPU ms/encode', {r:round(median(v)/conditions[name]/1e6,5) for r,v in vals.items()})
        for a,b in [('bulk','stock'),('twopass','bulk'),('fused','twopass'),('c17-fused','c17-two'),
                    ('cpp20-fused','cpp20-two'),('fused','c17-fused'),('fused','cpp20-fused')]:
            q=sorted(x/y for x,y in zip(vals[a],vals[b]))
            print(a+'/'+b, round(median(q),4),sum(x<1 for x in q),round(q[12],4))
print(len(cases),'fixtures x',len(roles),'native roles;',len(timing),'timed rows')
