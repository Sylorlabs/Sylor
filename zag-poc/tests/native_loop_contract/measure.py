import pathlib,sys,os,random,subprocess,time,csv,statistics,json
w=pathlib.Path(sys.argv[1]).resolve()
expected=json.loads((w/'expected.json').read_text());expected.pop('controls')
roles={r:r for r in ('c-old','c-extent','cpp-old','cpp-extent','cpp-abi-old','cpp-abi-extent')}
roles.update({r:'clock-'+r for r in ('off','loop','extent','bounded')});roles['repeat']='clock-off'
cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
rng=random.Random(928517);rows=[]
def run(case,role,rep):
    t=time.perf_counter_ns();p=subprocess.run([str(w/roles[role]),str(w/(case+'.bin'))],capture_output=True,check=True,timeout=30);wall=time.perf_counter_ns()-t
    a,b,ms=map(int,p.stdout.splitlines());assert [a,b]==expected[case][:2] and ms>=0 and not p.stderr,(case,role,p.stdout,p.stderr)
    if rep>=0:rows.append((case,rep,role,ms,wall))
for case in expected:
    for role in roles:run(case,role,-1)
for rep in range(19):
    cases=list(expected);rng.shuffle(cases)
    for case in cases:
        order=list(roles);rng.shuffle(order)
        for role in order:run(case,role,rep)
with (w/'pairs.csv').open('w') as f:
    csvw=csv.writer(f,lineterminator='\n');csvw.writerow(('case','block','role','clock_ms','wall_ns'));csvw.writerows(rows)
def compare(a,b):
    ratios=[x/y for x,y in zip(a,b) if y>0];v=sorted(ratios)
    if len(v)!=19:return dict(unquantifiable=True,nonzero_pairs=len(v),wins=sum(x<y for x,y in zip(a,b)))
    return dict(median=statistics.median(v),order_interval=[v[4],v[14]],wins=sum(x<y for x,y in zip(a,b)))
out={}
for case in expected:
    by={r:[] for r in roles}
    for c,i,r,m,n in rows:
        if c==case:by[r].append((m,n))
    def metrics(j):
        v={k:[x[j] for x in a] for k,a in by.items()}
        comparisons=[('repeat','off'),('loop','off'),('extent','loop'),('bounded','off'),('extent','off'),('loop','cpp-old'),('extent','cpp-extent'),('loop','cpp-abi-old'),('extent','cpp-abi-extent'),('cpp-extent','cpp-old'),('c-extent','c-old')]
        return dict(medians={k:statistics.median(a)/(1e6 if j else 1) for k,a in v.items()},pairs={a+'/'+b:compare(v[a],v[b]) for a,b in comparisons})
    out[case]=dict(kernel_ms=metrics(0),process_wall_ms=metrics(1))
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=len(expected)*len(roles),exact=len(rows)+len(expected)*len(roles),cases=out),indent=2))
