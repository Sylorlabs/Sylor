import pathlib,sys,subprocess,json,random,os,time,statistics,csv
e,pin=map(pathlib.Path,sys.argv[1:]);p=e/'probe2';rng=random.Random(218)
cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
cases={k:pin/v for k,v in [('parser','selfhost/parse.syl'),('typed','selfhost/typed.syl'),('native','selfhost/native/ncodegen.syl'),('lexer','selfhost/lex.syl')]}
cases.update({k:e/'fixtures'/f'{k}.syl' for k in ('tiny','nested','prefix','lookalikes')})
# Contextual negative cases are held separately. Larger valid fstring corpus
# constructed by repeating real syntax with distinct names for direct lexer.
f=e/'fixtures'/'interpolation_bulk.syl'
base=(e/'fixtures'/'nested.syl').read_text()
f.write_text(''.join(base.replace('sample',f'sample{i}') for i in range(2000)))
cases['interpolation_bulk']=f
cases['late']=e/'fixtures'/'late.syl'
runs=[]
modes={'off':'off','repeat':'off','on':'on','restore':'restore'}
def run(k,r,i):
 s=cases[k];start=time.monotonic_ns();q=subprocess.run([str(p),modes[r],'clock',str(s)],cwd=s.parent,capture_output=True,check=True,timeout=90);wall=time.monotonic_ns()-start
 n,ms=map(int,q.stdout.splitlines());assert not q.stderr and ms>=0
 if k in expected:assert n==expected[k]
 else:expected[k]=n
 if i>=0:runs.append((k,i,r,n,ms,wall))
expected={}
for k in cases:
 for r in modes:run(k,r,-1)
for i in range(19):
 ks=list(cases);rng.shuffle(ks)
 for k in ks:
  rs=list(modes);rng.shuffle(rs)
  for r in rs:run(k,r,i)
with (e/'pairs2.csv').open('w') as f:
 o=csv.writer(f,lineterminator='\n');o.writerow(('case','block','role','tokens','kernel_ms','wall_ns'));o.writerows(runs)
def ratio(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);d={'wins':sum(x<y for x,y in zip(a,b)),'nonzero':len(v)}
 if len(v)==19:d.update(median=statistics.median(v),interval=[v[4],v[14]])
 return d
results={}
for k,s in cases.items():
 result={'bytes':s.stat().st_size,'tokens':expected[k]}
 for idx,key in ((4,'kernel_ms'),(5,'process_wall_ms')):
  v={r:[x[idx] for x in runs if x[0]==k and x[2]==r] for r in modes}
  result[key]=dict(medians={r:statistics.median(x)/(1e6 if idx==5 else 1) for r,x in v.items()},on_off=ratio(v['on'],v['off']),aa=ratio(v['repeat'],v['off']),restore_off=ratio(v['restore'],v['off']),on_restore=ratio(v['on'],v['restore']))
 results[k]=result
print(json.dumps(dict(cpu=cpu,measured=len(runs),warm=len(cases)*4,cases=results),indent=2))
