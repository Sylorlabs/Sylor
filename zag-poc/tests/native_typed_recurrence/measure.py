import pathlib,sys,os,random,subprocess,time,csv,statistics,json
w,old=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:])
cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(384192)
checker=json.loads((old/'expected.json').read_text());checker.pop('controls')
hs=json.loads((w/'hash_expected.json').read_text());hs.pop('hash_controls')
cr={r:'checker-'+r for r in ('c-old','c-qr','cpp-old','cpp-qr','cpp-abi-old','cpp-abi-qr')}
cr.update(off='checker_clock-off',repeat='checker_clock-off',on='checker_clock-on',qr_source='checker_qr_clock')
hr={'off':'hash_clock-off','repeat':'hash_clock-off','on':'hash_clock-on','c':'hash-c','cpp':'hash-cpp','cpp-abi':'hash-cpp-abi'}
jobs=[('checker',case,old,vals[:2],cr) for case,vals in checker.items()]+[('hash',case,w,vals,hr) for case,vals in hs.items()]
rows=[]
def run(group,case,src,exp,roles,role,rep):
 t=time.perf_counter_ns();p=subprocess.run([str(w/roles[role]),str(src/(case+'.bin'))],capture_output=True,check=True,timeout=30);wall=time.perf_counter_ns()-t
 a,b,ms=map(int,p.stdout.splitlines());assert [a,b]==exp and ms>=0 and not p.stderr,(group,case,role,p.stdout,p.stderr)
 if rep>=0:rows.append((group,case,rep,role,ms,wall))
for j in jobs:
 for r in j[-1]:run(*j,r,-1)
for rep in range(19):
 order=jobs.copy();rng.shuffle(order)
 for j in order:
  roles=list(j[-1]);rng.shuffle(roles)
  for r in roles:run(*j,r,rep)
with (w/'pairs.csv').open('w') as f:
 x=csv.writer(f,lineterminator='\n');x.writerow(('group','case','block','role','clock_ms','wall_ns'));x.writerows(rows)
def compare(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);d=dict(wins=sum(x<y for x,y in zip(a,b)),nonzero_pairs=len(v))
 if len(v)==19:d.update(median=statistics.median(v),order_interval=[v[4],v[14]])
 return d
out={}
for group,case,src,exp,roles in jobs:
 by={r:[] for r in roles}
 for g,c,i,r,m,n in rows:
  if (g,c)==(group,case):by[r].append((m,n))
 def metrics(j):
  v={k:[x[j] for x in a] for k,a in by.items()}
  comparisons=[('repeat','off'),('on','off')]
  if group=='checker':comparisons += [('qr_source','off'),('on','qr_source'),('on','cpp-qr'),('on','cpp-old'),('on','cpp-abi-qr'),('cpp-qr','cpp-old'),('c-qr','c-old')]
  else:comparisons += [('on','cpp'),('on','cpp-abi'),('on','c')]
  return dict(medians={k:statistics.median(a)/(1e6 if j else 1) for k,a in v.items()},pairs={a+'/'+b:compare(v[a],v[b]) for a,b in comparisons})
 out[group+'/'+case]=dict(kernel_ms=metrics(0),process_wall_ms=metrics(1))
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=sum(len(j[-1]) for j in jobs),exact=len(rows)+sum(len(j[-1]) for j in jobs),cases=out),indent=2))
