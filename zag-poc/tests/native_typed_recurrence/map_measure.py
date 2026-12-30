import pathlib,sys,os,random,subprocess,time,csv,statistics,json
w=pathlib.Path(sys.argv[1]).resolve();cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(724931)
roles={'off':'map_workload-off','repeat':'map_workload-off','on':'map_workload-on','c':'map-c','cpp':'map-cpp'}
cases={k:json.loads((w/('map_'+k+'.json')).read_text()) for k in ('identifiers','longkeys')}
rows=[]
def run(case,role,rep):
 t=time.perf_counter_ns();p=subprocess.run([str(w/roles[role]),str(w/('map_'+case+'.bin'))],capture_output=True,check=True,timeout=30);wall=time.perf_counter_ns()-t
 a,b,c,insert,lookup=map(int,p.stdout.splitlines())
 assert [a,b,c]==cases[case] and insert>=0 and lookup>=0 and not p.stderr
 if rep>=0:rows.append((case,rep,role,insert,lookup,insert+lookup,wall))
for k in cases:
 for r in roles:run(k,r,-1)
for rep in range(19):
 cs=list(cases);rng.shuffle(cs)
 for k in cs:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(k,r,rep)
with (w/'map-pairs.csv').open('w') as f:
 x=csv.writer(f,lineterminator='\n');x.writerow(('case','block','role','insert_ms','lookup_ms','total_ms','wall_ns'));x.writerows(rows)
def cmp(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);d=dict(wins=sum(x<y for x,y in zip(a,b)),nonzero_pairs=len(v))
 if len(v)==19:d.update(median=statistics.median(v),order_interval=[v[4],v[14]])
 return d
out={}
for case in cases:
 by={r:[] for r in roles}
 for c,i,r,*m in rows:
  if c==case:by[r].append(m)
 def metrics(j):
  v={k:[x[j] for x in a] for k,a in by.items()}
  return dict(medians={k:statistics.median(a)/(1e6 if j==3 else 1) for k,a in v.items()},pairs={a+'/'+b:cmp(v[a],v[b]) for a,b in [('repeat','off'),('on','off'),('on','cpp'),('on','c')]})
 out[case]={n:metrics(j) for j,n in enumerate(('insert_ms','lookup_ms','kernel_ms','process_wall_ms'))}
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=10,exact=len(rows)+10,cases=out),indent=2))
