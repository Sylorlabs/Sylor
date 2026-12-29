"""Matched post-decode trace. Pass initialized match_clock scratch and CPU."""
import csv,json,random,statistics,struct,subprocess,sys,zlib
from hashlib import sha256
from pathlib import Path

w=Path(sys.argv[1]).resolve()
cpu=sys.argv[2]
b=w/'zag-poc'
here=Path(__file__).resolve().parent
def run(*args):
    p=subprocess.run(args,cwd=b,capture_output=True,timeout=45)
    if p.returncode:raise RuntimeError((args,p.returncode,p.stdout,p.stderr))
    return p.stdout
print_trace=run(sys.executable,'-B',here/'match_trace.py',w)
assert json.loads(print_trace)['matched_bytes']==65501, print_trace
(b/'trace_replay.syl').write_bytes((here/'trace_replay.syl').read_bytes())
run(w/'driver','trace_replay.syl','trace-replay.records','sylor-trace','off','unchecked')
run('gcc','-O3','-march=native','-flto','-std=c17',here/'trace_replay.c','-o','c17-trace')
run('g++','-O3','-march=native','-flto','-std=c++20','-x','c++',here/'trace_replay.c','-o','cpp20-trace')
rng=random.Random(260728)
perf=random.Random(89174)
pattern=b'function point(){return [x+y,z];}\n'
structured=(pattern*2048)[:65536]
density=bytes(rng.choices(range(32),weights=range(1,33),k=32768))
short=b'kite kite kite kite'
cases={'long':(structured,128),'literals':(density,32),'tiny':(short,512)}
langs=['sylor','c17','cpp20']
exact={}
def stat(xs):
    v=sorted(xs)
    return dict(ratio=round(statistics.median(v),5),interval=[round(v[4],5),round(v[14],5)],wins=sum(x<1 for x in v))
def capture(expected):
    (b/'trace-input').write_bytes(zlib.compress(expected))
    rows=run(b/'match-trace','trace-input','1','1048576','trace-output').decode().splitlines()
    assert list(map(int,rows[-2:]))==[0,-1] and (b/'trace-output').read_bytes()==expected
    matches=[tuple(map(int,r.split()[1:])) for r in rows[:-3] if r.startswith('match ')]
    assert len(matches)==len(rows)-3
    out=bytearray(); ops=[];cap=256; fit_count=0
    def append(v):
        nonlocal cap
        if len(out)==cap: cap*=2
        out.append(v)
    for start,before,d,n in matches:
        assert len(out)<=start and 0<d<=start and 3<=n<=258 and start+n<=len(expected)
        while len(out)<start:
            v=expected[len(out)]
            ops.append((0,v,0));append(v)
        assert cap==before
        fit=start+n<=cap
        fit_count+=fit
        ops.append((d,n,int(fit)))
        for _ in range(n): append(out[-d])
    while len(out)<len(expected):
        v=expected[len(out)]
        ops.append((0,v,0));append(v)
    assert out==expected
    payload=b''.join(struct.pack('<3q',*x) for x in ops)
    return payload,len(ops),len(matches),fit_count

with (w/'trace-replay.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','round','order','lang','variant','ns_total','reps'])
    for name,(expected,reps) in cases.items():
        payload,n,m,fit=capture(expected)
        if name=='long': assert (n,m,fit)==(289,254,246)
        (b/'replay-input').write_bytes(payload)
        samples=[]
        for r in range(-2,19):
            todo=[(l,p) for l in langs for p in ('legacy','repeat','staged')]
            perf.shuffle(todo)
            bucket={}
            for order,(lang,plan) in enumerate(todo):
                ns=int(run('taskset','-c',cpu,b/f'{lang}-trace','replay-input',str(len(expected)),str(reps),plan,'replay-output',str(n)))
                assert ns>0 and (b/'replay-output').read_bytes()==expected,(name,lang,plan)
                bucket[lang,plan]=ns/reps
                if r>=0:writer.writerow([name,r,order,lang,plan,ns,reps])
            if r>=0:samples.append(bucket)
        record={}
        for l in langs:
            record[l]=dict(legacy_ns=statistics.median(p[l,'legacy'] for p in samples),
                           staged_ns=statistics.median(p[l,'staged'] for p in samples),
                           staged_legacy=stat([p[l,'staged']/p[l,'legacy'] for p in samples]),
                           aa=stat([p[l,'repeat']/p[l,'legacy'] for p in samples]))
        exact[name]=dict(operations=n,matches=m,fits=fit,decoded=len(expected),trace_sha256=sha256(payload).hexdigest(),
                         cases=record,sylor_cpp20_staged=stat([p['sylor','staged']/p['cpp20','staged'] for p in samples]))
binaries={}
for lang in langs:
    p=b/f'{lang}-trace'
    binaries[lang]=sha256(p.read_bytes()).hexdigest()
print(json.dumps(dict(cpu=cpu,gcc=run('gcc','-dumpfullversion').decode().strip(),binaries=binaries,
                      verified=513,warmup=54,cases=exact),indent=2))
