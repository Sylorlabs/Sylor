"""Run only AFTER all validation passes and exclusive pinned CPU approval."""
import json,sys,pathlib,subprocess,time,random,statistics,os
w=pathlib.Path(sys.argv[1]).resolve(); cpu=int(sys.argv[2]); rounds=int(sys.argv[3]) if len(sys.argv)>3 else 11
assert 7<=rounds<=15
oracle=json.loads((w/'oracle.json').read_text()); expected=oracle['checksum']
langs=('syl','c','cpp'); modes=('exact','f32','f64','numerator','observer','load')
pairs=[(l,m) for l in langs for m in modes]
def cpu_stat():
    for line in open('/proc/stat'):
        if line.startswith(f'cpu{cpu} '):return [int(x) for x in line.split()[1:]]
    raise RuntimeError('missing cpu')
def quiet(require=True):
    a=cpu_stat();time.sleep(2);b=cpu_stat()
    ds=[y-x for x,y in zip(a,b)];n=sum(ds[:8]);idle=ds[3]+ds[4]
    rec=dict(cpu=cpu,ticks=ds,idle_fraction=idle/n if n else 0,steal_fraction=ds[7]/n if n else 1,load=open('/proc/loadavg').read().strip())
    if require:assert n and idle/n>=.90 and ds[7]/n<=.01,('quiet preflight failed',rec)
    return rec
def once(l,m):
    inp=w/('numerators.bin' if m=='observer' else 'tuples.bin')
    start=time.perf_counter_ns()
    p=subprocess.run([str(w/(l+'-'+m)),str(inp)],capture_output=True,timeout=30)
    end=time.perf_counter_ns()
    assert p.returncode==0 and not p.stderr,(l,m,p.returncode,p.stderr)
    setup,kernel,s,ab=map(int,p.stdout.splitlines())
    assert setup>=0 and kernel>0 and [s,ab]==expected[m],(l,m,setup,kernel,s,ab,expected[m])
    return dict(setup_ns=setup,kernel_ns=kernel,wall_ns=end-start,sum=s,abs_sum=ab)
assert os.sched_getaffinity(0)=={cpu},os.sched_getaffinity(0)
pre=quiet()
for l,m in pairs:once(l,m)
aa=[]
for i in range(5):
    for l in ('syl','cpp'):
        a=once(l,'exact');b=once(l,'exact')
        aa.append(dict(lang=l,a=a,b=b,ratio=max(a['kernel_ns'],b['kernel_ns'])/min(a['kernel_ns'],b['kernel_ns'])))
r=random.Random(99517);data=[]
for i in range(rounds):
    order=pairs[:];r.shuffle(order)
    for l,m in order:
        a=once(l,m);a.update(round=i,lang=l,mode=m);data.append(a)
post=quiet(False)
def median(xs):return statistics.median(xs)
summary={}
for l,m in pairs:
    k=[q['kernel_ns'] for q in data if q['lang']==l and q['mode']==m]
    s=[q['setup_ns'] for q in data if q['lang']==l and q['mode']==m]
    summary[l+'-'+m]=dict(median_ms=median(k)/1e6,min_ms=min(k)/1e6,max_ms=max(k)/1e6,setup_ms=median(s)/1e6,ns_per_row=median(k)/oracle['rows'])
aa_m={l:median([z['ratio'] for z in aa if z['lang']==l]) for l in ('syl','cpp')}
aa_max={l:max(z['ratio'] for z in aa if z['lang']==l) for l in ('syl','cpp')}
def ratios(a,b):
    la,ma=a;lb,mb=b
    def lookup(l,m,i):return next(z['kernel_ns'] for z in data if z['lang']==l and z['mode']==m and z['round']==i)
    rs=[lookup(la,ma,i)/lookup(lb,mb,i) for i in range(rounds)]
    return dict(median=median(rs),min=min(rs),max=max(rs),a_slower=sum(x>1 for x in rs),pairs=rounds)
compare={f'{l}-exact/{l}-{m}':ratios((l,'exact'),(l,m)) for l in langs for m in ('f32','f64')}
compare.update({f'syl-exact/{l}-exact':ratios(('syl','exact'),(l,'exact')) for l in ('c','cpp')})
# Fail conservative if exact A/A spread large; retain raw data regardless.
stable=post["idle_fraction"]>=.90 and post["steal_fraction"]<=.01 and all(x<=1.10 for x in aa_m.values()) and all(x<=1.30 for x in aa_max.values())
receipt=dict(pre=pre,post=post,aa=aa,aa_median=aa_m,aa_max=aa_max,stable=stable,oracle=oracle,summary=summary,comparisons=compare,raw=data)
(w/'timing.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:receipt[k] for k in ('pre','post','aa_median','aa_max','stable','oracle','summary','comparisons')},indent=2))
