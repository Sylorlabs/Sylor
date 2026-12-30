import pathlib,sys,subprocess,os,random,time,csv,statistics,json
e,p=map(pathlib.Path,sys.argv[1:]);probe=e/'probe2';cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(1083)
cases=['std/list.syl','selfhost/lex.syl','selfhost/parse.syl']
roles={'off':'off','repeat':'off','on':'on','restore':'restore'};expected={};rows=[]
def run(k,r,b):
 s=p/k;t=time.monotonic_ns();q=subprocess.run([str(probe),roles[r],'parseclock',str(s)],cwd=s.parent,capture_output=True,check=True,timeout=90);wall=time.monotonic_ns()-t
 n,ms=map(int,q.stdout.splitlines());assert not q.stderr and ms>=0
 if k in expected:assert n==expected[k]
 else:expected[k]=n
 if b>=0:rows.append((k,b,r,n,ms,wall))
for k in cases:
 for r in roles:run(k,r,-1)
for b in range(19):
 cs=cases.copy();rng.shuffle(cs)
 for k in cs:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(k,r,b)
with (e/'parse-pairs.csv').open('w') as f:
 o=csv.writer(f,lineterminator='\n');o.writerow(('case','block','role','decls','kernel_ms','wall_ns'));o.writerows(rows)
def ratio(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);return dict(wins=sum(x<y for x,y in zip(a,b)),nonzero=len(v),median=statistics.median(v) if len(v)==19 else None,interval=[v[4],v[14]] if len(v)==19 else None)
out={}
for k in cases:
 r={'decls':expected[k]}
 for j,l in [(4,'parse_ms'),(5,'wall_ms')]:
  v={b:[x[j] for x in rows if x[0]==k and x[2]==b] for b in roles}
  r[l]=dict(medians={b:statistics.median(a)/(1e6 if j==5 else 1) for b,a in v.items()},on_off=ratio(v['on'],v['off']),aa=ratio(v['repeat'],v['off']),restore_off=ratio(v['restore'],v['off']),on_restore=ratio(v['on'],v['restore']))
 out[k]=r
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=12,cases=out),indent=2))
