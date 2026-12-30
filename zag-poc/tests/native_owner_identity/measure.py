import pathlib,sys,os,random,subprocess,time,csv,statistics,json
w=pathlib.Path(sys.argv[1]).resolve();t=pathlib.Path(sys.argv[2]).resolve()
cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(399134)
roles={'off':'equality_map-hash','repeat':'equality_map-hash','on':'equality_map-identity','c':'c','cpp':'cpp','c_on':'c-identity','cpp_on':'cpp-identity'}
cases={(k,l):json.loads((t/('map_'+k+'.json')).read_text()) for k in ('identifiers','longkeys') for l in ('same','copy')}
rows=[]
def run(case,role,rep):
 k,l=case;path=str(t/('map_'+k+'.bin'));args=[str(w/roles[role]),path]+([path] if l=='copy' else [])
 start=time.perf_counter_ns();p=subprocess.run(args,capture_output=True,check=True,timeout=30);wall=time.perf_counter_ns()-start
 a,b,c,insert,lookup=map(int,p.stdout.splitlines())
 assert [a,b,c]==cases[case] and min(insert,lookup)>=0 and not p.stderr
 if rep>=0:rows.append((k,l,rep,role,insert,lookup,insert+lookup,wall))
for case in cases:
 for role in roles:run(case,role,-1)
for rep in range(19):
 cs=list(cases);rng.shuffle(cs)
 for case in cs:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(case,r,rep)
with (w/'pairs.csv').open('w') as f:
 x=csv.writer(f,lineterminator='\n');x.writerow(('case','layout','block','role','insert_ms','lookup_ms','total_ms','wall_ns'));x.writerows(rows)
def cmp(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);d=dict(wins=sum(x<y for x,y in zip(a,b)),nonzero=len(v))
 if len(v)==19:d.update(median=statistics.median(v),interval=[v[4],v[14]])
 return d
out={}
for case in cases:
 by={r:[] for r in roles}
 for k,l,i,r,*m in rows:
  if (k,l)==case:by[r].append(m)
 def metrics(j):
  v={k:[x[j] for x in a] for k,a in by.items()}
  return dict(medians={k:statistics.median(a)/(1e6 if j==3 else 1) for k,a in v.items()},pairs={a+'/'+b:cmp(v[a],v[b]) for a,b in [('repeat','off'),('on','off'),('on','cpp'),('on','cpp_on'),('cpp_on','cpp'),('c_on','c')]})
 out['/'.join(case)]={n:metrics(j) for j,n in enumerate(('insert_ms','lookup_ms','kernel_ms','wall_ms'))}
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=28,cases=out),indent=2))
