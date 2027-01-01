"""Predeclared timing protocol: invoke only after V2 native/ABI/seal + row gates and CPU grant."""
import json,sys,pathlib,subprocess,time,random,statistics,os,hashlib
w=pathlib.Path(sys.argv[1]).resolve(); cpu=int(sys.argv[2])
assert os.sched_getaffinity(0)=={cpu}
v=json.loads((w/'verified-v2.json').read_text()); assert v['verified'] and len(v['outputs'])==28
oracle=v['oracle']; expected=oracle['checksum']
modes=('exact','f32','f64','numerator','observer','load')
jobs=[('prior','exact')]+[('v2',m) for m in modes+('manual',)]+[(l,m) for l in ('c','cpp') for m in modes+('remainder',)]
assert len(jobs)==22
for l,m in jobs:
    name=l+'-'+m
    assert hashlib.sha256((w/name).read_bytes()).hexdigest()==v['outputs'][name]['binary_sha256']
ROUNDS=9; REPS=3; AA_PAIRS=5
def cpu_stat():
    for l in open('/proc/stat'):
        if l.startswith(f'cpu{cpu} '):return [int(x) for x in l.split()[1:]]
    raise RuntimeError('missing cpu')
def quiet():
    a=cpu_stat();time.sleep(2);b=cpu_stat()
    ds=[y-x for x,y in zip(a,b)];n=sum(ds[:8]);idle=ds[3]+ds[4]
    return dict(cpu=cpu,ticks=ds,idle_fraction=idle/n if n else 0,steal_fraction=ds[7]/n if n else 1,load=open('/proc/loadavg').read().strip())
def isquiet(q):return q['idle_fraction']>=.90 and q['steal_fraction']<=.01
def once(l,m):
    inp=w/('numerators.bin' if m=='observer' else 'tuples.bin')
    start=time.perf_counter_ns();p=subprocess.run([str(w/(l+'-'+m)),str(inp)],capture_output=True,timeout=30);end=time.perf_counter_ns()
    assert p.returncode==0 and not p.stderr,(l,m,p.returncode,p.stderr)
    setup,kernel,s,ab=map(int,p.stdout.splitlines())
    canonical='exact' if m in ('manual','remainder') else m
    assert setup>=0 and kernel>0 and [s,ab]==expected[canonical],(l,m,setup,kernel,s,ab,expected[canonical])
    return dict(setup_ns=setup,kernel_ns=kernel,wall_ns=end-start,sum=s,abs_sum=ab)
def block(l,m):
    raw=[once(l,m) for _ in range(REPS)]
    return dict(role=l,mode=m,raw=raw,**{k:sum(r[k] for r in raw)/REPS for k in ('setup_ns','kernel_ns','wall_ns')})
def mid(xs):return statistics.median(xs)
receipt=dict(oracle=oracle,protocol=dict(rounds=ROUNDS,block_reps=REPS,aa_pairs=AA_PAIRS,aa_median_limit=1.10,aa_max_limit=1.30),pre=quiet(),raw=[],aa=[],stable=False)
def save(): (w/'timing-v2.json').write_text(json.dumps(receipt,indent=2)+'\n')
if not isquiet(receipt['pre']):
    receipt['reason']='CPU not quiet; no timing';save();print(receipt['reason']);sys.exit(3)
for l,m in jobs:once(l,m)
# A/A upfront on prior, candidate, exact same-plan C++ & remainder C++.
aajobs=[('prior','exact'),('v2','exact'),('cpp','exact'),('cpp','remainder')]
for i in range(AA_PAIRS):
    for l,m in aajobs:
        a=block(l,m);b=block(l,m)
        receipt['aa'].append(dict(a=a,b=b,ratio=max(a['kernel_ns'],b['kernel_ns'])/min(a['kernel_ns'],b['kernel_ns'])))
aamed={l+'-'+m:mid([z['ratio'] for z in receipt['aa'] if (z['a']['role'],z['a']['mode'])==(l,m)]) for l,m in aajobs}
aamax={l+'-'+m:max(z['ratio'] for z in receipt['aa'] if (z['a']['role'],z['a']['mode'])==(l,m)) for l,m in aajobs}
receipt.update(aa_median=aamed,aa_max=aamax,after_aa=quiet());save()
if not isquiet(receipt['after_aa']) or any(x>1.10 for x in aamed.values()) or any(x>1.30 for x in aamax.values()):
    receipt['reason']='A/A confidence failed; no comparative timings';save();print(json.dumps({k:receipt[k] for k in ('reason','pre','after_aa','aa_median','aa_max')},indent=2));sys.exit(4)
rng=random.Random(99518)
groups=[[('prior','exact'),('v2','exact')],[('c','exact'),('c','remainder')],[('cpp','exact'),('cpp','remainder')]]
used={x for group in groups for x in group}
groups += [[x] for x in jobs if x not in used]
for rnd in range(ROUNDS):
    order=[g[:] for g in groups];rng.shuffle(order)
    for g in order:
        rng.shuffle(g)
        for l,m in g:
            a=block(l,m);a['round']=rnd;receipt['raw'].append(a)
    save()
receipt['post']=quiet()
summary={}
for l,m in jobs:
    runs=[q for q in receipt['raw'] if (q['role'],q['mode'])==(l,m)]
    summary[l+'-'+m]={k+'_median_ms':mid([q[k] for q in runs])/1e6 for k in ('setup_ns','kernel_ns','wall_ns')}
    summary[l+'-'+m].update(kernel_min_ms=min(q['kernel_ns'] for q in runs)/1e6,kernel_max_ms=max(q['kernel_ns'] for q in runs)/1e6)
def ratios(a,b):
    def find(l,m,i):return next(z['kernel_ns'] for z in receipt['raw'] if (z['role'],z['mode'],z['round'])==(l,m,i))
    rs=[find(*a,i)/find(*b,i) for i in range(ROUNDS)]
    return dict(median=mid(rs),min=min(rs),max=max(rs),a_slower=sum(r>1 for r in rs),pairs=ROUNDS)
comparisons={}
for a,b in [
    (('prior','exact'),('v2','exact')),(('v2','manual'),('v2','exact')),
    (('v2','exact'),('c','exact')),(('v2','exact'),('cpp','exact')),
    (('v2','exact'),('c','remainder')),(('v2','exact'),('cpp','remainder')),
    (('c','exact'),('c','remainder')),(('cpp','exact'),('cpp','remainder')),
]+[((l,'exact'),(l,m)) for l in ('v2','c','cpp') for m in ('f32','f64')]:
    comparisons['-'.join(a)+' / '+'-'.join(b)]=ratios(a,b)
receipt.update(summary=summary,comparisons=comparisons,stable=isquiet(receipt['post']))
if not receipt['stable']:receipt['reason']='postflight CPU interference; comparative timing inconclusive'
save()
print(json.dumps({k:receipt[k] for k in ('pre','after_aa','post','aa_median','aa_max','stable','oracle','summary','comparisons')},indent=2))
