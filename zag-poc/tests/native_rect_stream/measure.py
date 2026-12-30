import pathlib,sys,subprocess,time,random,os,csv,json,statistics
e=pathlib.Path(sys.argv[1]);cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(220412)
cases={'tiny':(8,9,5),'narrow':(3,1024,401),'square':(256,256,200),'odd':(263,257,257),'seeded':(679,511,31,'seed'),'large':(2048,2048,8,'seed')}
roles={'off':'off','repeat':'off','v1':'v1','v2':'v2','v4':'v4','cpp':'cpp','cppscalar':'cppscalar'}
expected={};rows=[]
def run(k,r,b):
 st=time.perf_counter_ns();q=subprocess.run([str(e/('rect-perf-'+roles[r])),*map(str,cases[k])],capture_output=True,check=True,timeout=45);wall=time.perf_counter_ns()-st
 assert not q.stderr
 if k in expected:assert q.stdout==expected[k],(k,r,q.stdout,expected[k])
 else:expected[k]=q.stdout
 if b>=0:rows.append((k,b,r,wall))
for k in cases:
 for r in roles:run(k,r,-1)
for b in range(19):
 ks=list(cases);rng.shuffle(ks)
 for k in ks:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(k,r,b)
 with (e/'running-pairs.csv').open('w') as f:
  c=csv.writer(f,lineterminator='\n');c.writerow(('case','block','role','wall_ns'));c.writerows(rows)
(e/'pairs.csv').write_bytes((e/'running-pairs.csv').read_bytes())
def cmp(a,b):
 v=sorted(x/y for x,y in zip(a,b));return dict(wins=sum(x<y for x,y in zip(a,b)),median=statistics.median(v),interval=[v[4],v[14]])
out={}
for k in cases:
 v={r:[t for a,b,s,t in rows if a==k and s==r] for r in roles}
 out[k]=dict(args=cases[k],answer=expected[k].decode().strip(),medians_ms={r:statistics.median(x)/1e6 for r,x in v.items()},pairs={a+'/'+b:cmp(v[a],v[b]) for a,b in [('repeat','off'),('v1','off'),('v2','off'),('v4','off'),('v4','v1'),('v4','v2'),('v4','cpp'),('v1','cppscalar')]})
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=len(cases)*len(roles),results=out),indent=2))
