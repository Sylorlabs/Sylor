"""Setup-inclusive process wall, matched corpus, paired randomized blocks, exact checks."""
import csv,hashlib,json,os,pathlib,random,statistics,subprocess,sys,time
w=pathlib.Path(sys.argv[1]).resolve(); expected=json.loads((w/'expected.json').read_text())
rng=random.Random(527716); cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
roles={'off':'bench-off','repeat':'bench-off','on':'bench-on','c':'ref-c','cpp':'ref-cpp'}
rows=[]
def run(case,role,rep):
    cmd=[str(w/roles[role]),str(w/(case+'.bin'))]
    t=time.perf_counter_ns();p=subprocess.run(cmd,capture_output=True,timeout=20,check=True);dt=time.perf_counter_ns()-t
    assert p.stdout==(str(expected[case])+'\n').encode() and p.stderr==b'',(case,role,p.stdout,p.stderr)
    if rep>=0:rows.append((case,rep,role,dt))
for case in expected:
    for r in roles:run(case,r,-1)
for rep in range(19):
    cases=list(expected);rng.shuffle(cases)
    for case in cases:
        order=list(roles);rng.shuffle(order)
        for r in order:run(case,r,rep)
with (w/'pairs.csv').open('w') as f:
    out=csv.writer(f,lineterminator='\n');out.writerow(('case','block','role','ns'));out.writerows(rows)
def ci(v):
    # Order-statistic interval around median; 19 values, 5th/15th
    a=sorted(v);return [a[4],a[14]]
result={}
for case in expected:
    by={r:{} for r in roles}
    for c,i,r,t in rows:
        if c==case:by[r][i]=t
    def compare(a,b):
        ratio=[by[a][i]/by[b][i] for i in range(19)]
        return dict(median=statistics.median(ratio),order_interval=ci(ratio),wins=sum(x<1 for x in ratio))
    result[case]=dict(expected=expected[case],median_ms={r:statistics.median(x.values())/1e6 for r,x in by.items()},on_off=compare('on','off'),repeat_off=compare('repeat','off'),on_cpp=compare('on','cpp'),on_c=compare('on','c'))
print(json.dumps(dict(cpu=cpu,checks=len(rows)+4*len(roles),measured=len(rows),results=result),indent=2))
