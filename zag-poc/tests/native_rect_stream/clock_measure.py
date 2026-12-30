import pathlib,sys,subprocess,time,random,os,csv,json,statistics
e=pathlib.Path(sys.argv[1]);cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(11283)
cases={'narrow':(3,1024,401),'square':(256,256,200),'odd':(263,257,257),'seeded':(679,511,31,'seed'),'large':(2048,2048,8,'seed')}
roles={'cli':'cli','off':'off','repeat':'off','v1':'v1','v2':'v2','v4':'v4','cpp':'cpp','cppscalar':'cppscalar'}
expected={};rows=[]
def run(k,r,b):
 st=time.perf_counter_ns();q=subprocess.run([str(e/('rect-clock-'+roles[r])),*map(str,cases[k])],capture_output=True,check=True,timeout=45);wall=time.perf_counter_ns()-st
 assert not q.stderr
 ans,ms=q.stdout.splitlines();ms=int(ms);assert ms>=0
 if k in expected:assert ans==expected[k],(k,r,ans,expected[k])
 else:expected[k]=ans
 if b>=0:rows.append((k,b,r,ms,wall))
for k in cases:
 for r in roles:run(k,r,-1)
for b in range(19):
 ks=list(cases);rng.shuffle(ks)
 for k in ks:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(k,r,b)
 with (e/'clock-running.csv').open('w') as f:
  c=csv.writer(f,lineterminator='\n');c.writerow(('case','block','role','kernel_ms','wall_ns'));c.writerows(rows)
(e/'clock-pairs.csv').write_bytes((e/'clock-running.csv').read_bytes())
def cmp(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);d=dict(wins=sum(x<y for x,y in zip(a,b)),nonzero=len(v))
 if len(v)==19:d.update(median=statistics.median(v),interval=[v[4],v[14]])
 return d
out={}
for k in cases:
 out[k]=dict(args=cases[k],answer=expected[k].decode())
 for j,phase in ((3,'kernel_ms'),(4,'wall_ms')):
  v={r:[row[j] for row in rows if row[0]==k and row[2]==r] for r in roles}
  out[k][phase]={'medians':{r:statistics.median(x)/(1e6 if j==4 else 1) for r,x in v.items()},'pairs':{a+'/'+b:cmp(v[a],v[b]) for a,b in [('repeat','off'),('off','cli'),('v1','off'),('v2','off'),('v4','off'),('v4','cli'),('v4','cpp'),('v1','cppscalar')]}}
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=len(cases)*len(roles),results=out),indent=2))
