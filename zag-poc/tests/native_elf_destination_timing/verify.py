from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import os
import random
import statistics
import struct
import subprocess
import tempfile

ap=argparse.ArgumentParser()
ap.add_argument('native',type=Path)
ap.add_argument('output',type=Path)
ap.add_argument('--cpu',type=int,default=2)
ap.add_argument('--rounds',type=int,default=18)
args=ap.parse_args()
os.sched_setaffinity(0,{args.cpu})
wd=args.native.resolve()
exe=wd/'bench-dex'
rng=random.Random(8810934)
cases=[('tiny','tiny.syl',0,0),('raw','mixed.syl',0,0),
       ('rank','mixed.syl',1,0),('clamp','mixed.syl',2,0),
       ('raw-padded','mixed.syl',0,65536),('branch-source','branch.syl',0,0)]
expected={
 'raw':'87c1d0b3b5e907f9ab8e2f31d35a3513151419b30718cccb7c5715e3c0ea4c0a',
 'rank':'3aedf22d1efbdf44b9afc4a33ab1d5e425192cf52994a29839b58f4ed29b1122',
 'clamp':'d3bfe42454e7719f2a17a6639827bc8120da6182a94a836533d592a5b97aff51',
}
modes=['stock','exact','checked-copy','direct','aa0','aa1']
def launch(source,lane,pad,mode,reps,warm):
    r=subprocess.run([exe,source,str(lane),str(pad),mode,str(reps),str(warm)],cwd=wd,
          capture_output=True,timeout=45,check=True)
    assert not r.stderr,(source,mode,r.stderr)
    return r.stdout
def timeone(source,lane,pad,mode,reps,warm,stamp):
    a=list(map(int,launch(source,lane,pad,mode,reps,warm)[:-1].split(b'|')))
    assert len(a)==7 and a[0]>0 and a[1]>0 and a[2]==reps and a[3]==stamp*reps and a[5]==0,(mode,a)
    assert a[4]>0 and a[4]%reps==0 and a[6]>0,(mode,a)
    return a
rows=[];receipts=[]
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'witness'
    for case,source,lane,pad in cases:
        a=launch(source,lane,pad,'verify',1,0)
        assert a[:7]==bytes.fromhex('7f454c46020101') and len(a)>232,case
        sha=sha256(a).hexdigest()
        if case in expected:assert sha==expected[case],(case,sha)
        f.write_bytes(a);f.chmod(0o700)
        r=subprocess.run([f],capture_output=True,timeout=5)
        assert (r.returncode,r.stdout,r.stderr)==(42,b'',b''),case
        size=len(a);code=struct.unpack_from('<Q',a,96)[0]-232
        stamp=size+a[0]+a[-1]
        c=max(timeone(source,lane,pad,mode,2,1,stamp)[1] for mode in modes)
        reps=max(2,min(128,30_000_000*2//max(1,c)))
        warm=max(1,min(4,reps//4))
        for mode in modes:timeone(source,lane,pad,mode,1,1,stamp)
        grouped={}
        for i in range(args.rounds):
            # Alternating cyclic six-role blocks balances every position.
            if i%6==0:
                order=modes[:];rng.shuffle(order)
            ords=order[i%6:]+order[:i%6]
            for pos,mode in enumerate(ords):
                a=timeone(source,lane,pad,mode,reps,warm,stamp)
                grouped[mode,i]=a
                rows.append([case,i,pos,mode,warm,*a])
        pairs={}
        for k,x,y in [('exact/stock','exact','stock'),('direct/exact','direct','exact'),
                       ('direct/stock','direct','stock'),('direct/checked-copy','direct','checked-copy'),('checked-copy/exact','checked-copy','exact'),('aa0/aa1','aa0','aa1')]:
            pairs[k]={}
            for metric,j in (('wall',0),('cpu',1)):
                ratios=[grouped[x,i][j]/grouped[y,i][j] for i in range(args.rounds)]
                pairs[k][metric]=dict(median=statistics.median(ratios),
                    ordered=sorted(ratios),wins=sum(t<1 for t in ratios))
        values={mode:dict(cpu_ns=statistics.median(grouped[mode,i][1]/reps for i in range(args.rounds)),
            wall_ns=statistics.median(grouped[mode,i][0]/reps for i in range(args.rounds)),
            logical_allocs=sorted({grouped[mode,i][4]//reps for i in range(args.rounds)}))
            for mode in modes}
        receipts.append(dict(case=case,source_sha256=sha256((wd/source).read_bytes()).hexdigest(),
            file_sha256=sha,bytes=size,text_bytes=code,reps=reps,warm=warm,values=values,ratios=pairs))
        print(case,code,reps,{k:round(t['cpu']['median'],3) for k,t in pairs.items()},flush=True)
        with args.output.with_suffix('.partial.csv').open('w') as fp:csv.writer(fp).writerows(rows)
with args.output.open('w') as fp:
    wr=csv.writer(fp,lineterminator='\n')
    wr.writerow('case turn order mode warm wall_ns cpu_ns reps stamp allocations live_delta instructions'.split())
    wr.writerows(rows)
args.output.with_suffix('.partial.csv').unlink()
args.output.with_suffix('.json').write_text(json.dumps(dict(
    cpu=args.cpu,rounds=args.rounds,hash=sha256(exe.read_bytes()).hexdigest(),
    raw_hash=sha256(args.output.read_bytes()).hexdigest(),cases=receipts),indent=2)+'\n')
