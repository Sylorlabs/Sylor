"""Matched native transform+status/digest+release, clocks inside each ELF."""
import argparse
import csv
from hashlib import sha256
import json
from functools import lru_cache
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
from gcc_verify import jobs, rendered, wire
from parse_oracle import parse

p=argparse.ArgumentParser()
for n in ('sylor','c17','cpp20','out'):
    p.add_argument(n,type=Path)
p.add_argument('--cpu',type=int,default=2)
p.add_argument('--rounds',type=int,default=11)
p.add_argument('--verify',action='store_true')
p.add_argument('--only',action='append',default=[])
a=p.parse_args()
os.sched_setaffinity(0,{a.cpu})
bins={n:getattr(a,n).resolve() for n in ('sylor','c17','cpp20')}
rng=random.Random(13913)
rows=[]
receipts=[]
def invoke(args):
    proc=subprocess.run(args,capture_output=True,timeout=30,check=True)
    assert not proc.stderr,proc.stderr
    return proc.stdout

@lru_cache
def cycle(po,eo,data):
    from itertools import chain
    mul,add=1,0
    for v in chain((po,eo,len(data)),data):
        mul=(mul*33)&1073741823
        add=(add*33+v+1)&1073741823
    return mul,add

def receipt(po,eo,data,n):
    mul,add=cycle(po,eo,data)
    acc=17
    for _ in range(n):acc=(acc*mul+add)&1073741823
    return [n,po*n,eo*n,len(data)*n,acc]

def check_wire(lg,b,argv,want):
    for mode in (('stock','fused','bulk') if lg=='sylor' else ('wm0','wf0')):
        av=[b,*argv,mode]
        if lg!='sylor':av.extend(('1','0'))
        assert invoke(av)==wire(*want),(lg,mode,argv)

def check_clock(b,argv,mode,n,w,want):
    r=invoke([b,*argv,mode,str(n),str(w)]).strip()
    v=list(map(int,r.split(b'|')))
    assert len(v)==7 and 0<v[1]<=v[0]*2 and v[2:]==receipt(*want,n), (b,mode,v,receipt(*want,n))
    return v[0],v[1]

def write_csv(path,rows):
    with path.open('w') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('case round order lang mode repeats warmup wall_ns cpu_ns parsed encoded output_bytes checksum'.split())
        wr.writerows(rows)

with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp)/'input'
    nw=0
    for label,raw,lim,cap,nl in jobs():
        if not a.verify:break
        file.write_bytes(raw)
        argv=[file,*map(str,(*lim,cap,nl))]
        po,rr,*_=parse(raw,lim);eo,data=rendered(po,rr,cap,nl)
        for lang,b in bins.items():
            check_wire(lang,b,argv,(po,eo,data))
            nw+=3 if lang=='sylor' else 2
    if a.verify:
        print('Exact final image wire checks:',nw,flush=True)
    base=(1048576,30000,150000,1000)
    mixed=b'\r\n'.join(str(i).encode()+b',abc,"comma,inside","bare wrapper","double""quote"' for i in range(10000))
    assert len(mixed)>500000
    workloads=[
        ('empty',b'',65536,0),
        ('tiny',b'abc,"d,e"\n',65536,0),
        ('wide-unquoted',b'\n'.join([b','.join([b'A'*64]*8)]*24),65536,0),
        ('wide-gratuitous',b'\n'.join([b','.join([b'"'+b'A'*64+b'"']*8)]*24),65536,0),
        ('wide-escape',b'\r\n'.join([b','.join([b'"'+b'A'*60+b'""Z"']*8)]*24),65536,1),
        ('late-malformed',b'\n'.join([b'a,b,c,d']*192)+b'\n"late"x',1,1),
        ('mixed-half-meg',mixed,1048576,1),
        ('late-valid-cap',b'\n'.join([b'a,b,c,d']*192)+b'\n"late",x',1,1),
    ]
    if a.only:
        workloads=[e for e in workloads if e[0] in a.only]
        if set(a.only)!=set(e[0] for e in workloads):raise ValueError(a.only)
    for case,data,cap,nl in workloads:
        file.write_bytes(data)
        argv=[file,*map(str,(*base,cap,nl))]
        po,rr,*_=parse(data,base);eo,out=rendered(po,rr,cap,nl);want=(po,eo,out)
        for lang,b in bins.items():
            check_wire(lang,b,argv,want)
        # Same repetitions for all languages/roles on a case, chosen from a
        # discarded stock calibration. All results include a full byte digest.
        _,cal=check_clock(bins['sylor'],argv,'fwd',4,2,want)
        n=max(1,min(1500,16_000_000*4//max(cal,1)))
        w=max(1,min(32,n//4))
        roles=[('sylor',v) for v in ('fwd','bulk','dig')]+[(lg,v) for lg in ('c17','cpp20') for v in ('fwd','dig')]
        for lg,mode in roles:check_clock(bins[lg],argv,mode,3,1,want)
        for i in range(a.rounds):
            rng.shuffle(roles)
            for order,(lg,mode) in enumerate(roles):
                wall,cpu=check_clock(bins[lg],argv,mode,n,w,want)
                rows.append((case,i,order,lg,mode,n,w,wall,cpu,*receipt(*want,n)[1:]))
        receipts.append(dict(case=case,input_sha256=sha256(data).hexdigest(),input_bytes=len(data),
            cap=list((*base,cap,nl)),output_sha256=sha256(out).hexdigest(),
            output_bytes=len(out),parse_ok=po,encode_ok=eo,repeats=n,warmup=w))
        write_csv(a.out.with_name(a.out.name+'.partial'),rows)
        print(case,'repeats',n,flush=True)
write_csv(a.out,rows)
a.out.with_name(a.out.name+'.partial').unlink()
a.out.with_suffix('.json').write_text(json.dumps(dict(cpu=a.cpu, rounds=a.rounds, exact_wire_checks=nw,
    images={k:sha256(v.read_bytes()).hexdigest() for k,v in bins.items()}, work=receipts), indent=2)+'\n')
print('Paired median bulk/scalar and bulk/optimized controls; 9th sorted ratio:')
for case,*_ in workloads:
    t={(r[1],r[3],r[4]):r[8]/r[5] for r in rows if r[0]==case}
    for lang,mode in [('sylor','fwd'),('c17','fwd'),('cpp20','fwd')]:
        pairs=[t[i,'sylor','bulk']/t[i,lang,mode] for i in range(a.rounds)]
        print(case,lang,mode,round(statistics.median(pairs),4),round(sorted(pairs)[min(8,a.rounds-1)],4),
              sum(x<1 for x in pairs),statistics.median(t[i,'sylor','bulk'] for i in range(a.rounds)))
