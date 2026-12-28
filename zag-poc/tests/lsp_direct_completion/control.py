#!/usr/bin/env python3
"""Same-plan C++ completion-core comparison. No claims about stdio/RPC/I/O cost."""
import argparse,csv,hashlib,json,os,random,re,statistics,subprocess
from pathlib import Path
dump=lambda x:json.dumps(x,separators=(',',':')).encode()
def doccases(root):
    tiny='fn add(a: i32, b: i32) i32 { return a + b; }'
    collision='struct clash {} fn clash() void {} fn clash() void {} struct Z_only {} // fn ghost'
    return {
        'empty':('',[0]*31,8192),
        'no-match':(tiny,[2]*31,4096),
        'tiny':(tiny,[0]*31,4096),
        'collision-prefix':(collision,[0,9,3,7]*8,1024),
        'long-name':('fn '+'x'*385+'() void {} struct y {}',[0]*31,512),
        'growth':(' '.join(f'struct s_{i} {{}} fn item_{i}() void {{}}' for i in range(72)),[0]*31,64),
        'actual-isa':((root/'selfhost/native/isa.syl').read_text(),[0]*31,8),
        'actual-transport':((root/'selfhost/lsp/transport.syl').read_text(),[0]*31,64),
    }
def expected(raw,positions):
    def one(cursor):
        prefix=re.search(rb'[A-Za-z0-9_]*$',raw[:cursor])[0]
        seen=set(); items=[]
        for marker,kind in ((b'fn ',3),(b'struct ',7)):
            for m in re.finditer(rb'(?='+marker+rb'([A-Za-z0-9_]+))',raw):
                name=m[1]
                if name.startswith(prefix) and name not in seen:
                    seen.add(name); items.append(dict(label=name.decode(),kind=kind))
        return dump(dict(isIncomplete=False,items=items))+b'\n'
    return b''.join(one(i) for i in positions)
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('root',type=Path); p.add_argument('exe',type=Path); p.add_argument('out',type=Path)
p.add_argument('--cpu',type=int,default=3)
p.add_argument('--pairs',type=int,default=8)
p.add_argument('--verify-only',action='store_true')
a=p.parse_args()
assert a.pairs>=4 and a.pairs%2==0
root,exe,out=(q.resolve() for q in (a.root,a.exe,a.out))
assert subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not out.is_relative_to(root.parent) and not root.parent.is_relative_to(out)
os.sched_setaffinity(0,{a.cpu})
out.mkdir(parents=True,exist_ok=False)
sha=lambda x:hashlib.sha256(x).hexdigest()
(out/'manifest.txt').write_text(f'cpu={a.cpu}\nseed=8622\ncontrol={sha(exe.read_bytes())}\n')
ledger={}
for name,(doc,positions,rounds) in doccases(root).items():
    raw=dump(doc)[1:-1]
    path=out/(name+'.raw'); path.write_bytes(raw)
    exp=expected(raw,positions)
    pos=','.join(map(str,positions))
    ledger[name]=(path,pos,rounds,len(positions),exp)
    with (out/'manifest.txt').open('a') as f:
        f.write(f'{name} document_bytes={len(raw)} positions={len(positions)} rounds={rounds} raw_sha256={sha(raw)} expected_sha256={sha(exp)}\n')
def run(name,mode,reps):
    path,pos,rounds,num,exp=ledger[name]
    q=subprocess.run([exe,mode,path,str(reps),pos],timeout=20,check=True,capture_output=True)
    assert q.stdout==exp,(name,mode,q.stdout[:120],exp[:120])
    ns=int(q.stderr)
    assert ns>0
    return ns,sha(q.stdout)
for name in ledger:
    for mode in ('base','direct'):run(name,mode,1)
print('C++ exact completion-body preflights:',len(ledger)*2,flush=True)
if a.verify_only: raise SystemExit(0)
rng=random.Random(8622)
jobs=[]
for name in ledger:
    order=['base','direct']*(a.pairs//2);rng.shuffle(order)
    jobs.extend((name,i,v) for i,v in enumerate(order))
rng.shuffle(jobs)
report={n:[] for n in ledger}
with (out/'cpp-paired.csv').open('w',newline='') as f:
    c=csv.writer(f,lineterminator='\n')
    c.writerow(('fixture','pair','first','requests_per_arm','base_internal_ns','direct_internal_ns','response_sha256'))
    for name,i,first in jobs:
        rounds,n=ledger[name][2:4]
        obs={}
        for mode in (first,'base' if first=='direct' else 'direct'):obs[mode]=run(name,mode,rounds)
        b,tag=obs['base']; d,tag2=obs['direct']
        assert tag==tag2
        c.writerow((name,i,first,rounds*n,b,d,tag)); f.flush()
        report[name].append((b,d,rounds*n))
for n,rows in report.items():
    b=statistics.median(b/k for b,d,k in rows); d=statistics.median(d/k for b,d,k in rows)
    r=statistics.median(b/d for b,d,k in rows)
    print(n,'ns per request base/direct:',round(b),round(d),'paired base/direct:',round(r,5),'wins:',sum(b>d for b,d,k in rows),'/',len(rows),flush=True)
