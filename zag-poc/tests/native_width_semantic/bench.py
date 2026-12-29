from pathlib import Path
import subprocess,os,struct,random,json,statistics,zlib,hashlib,csv
w=Path(__file__).resolve().parent;b=w/'zag-poc';cpu=min(os.sched_getaffinity(0))
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
meta={}
def build(src,mode):
 p=b/f'{src}-{mode}'; rec=b/(p.name+'.records')
 raw,n,code=map(int,run(w/'driver',src+'.syl',rec,p,mode,'unchecked').split())
 rows=list(struct.iter_unpack('<6q',rec.read_bytes()))
 assert n==len(rows)
 meta[p.name]=dict(raw=raw,selected=n,code=code,sext=sum(x[0]==159 for x in rows))
 return p
for src in ('smoke','inflate_clock','trace_replay'):
 for m in ('off','on'):build(src,m)
a=run(b/'smoke-off');assert a==run(b/'smoke-on') and b'pass=14 fail=0' in a
rng=random.Random(260728);perf=random.Random(25211)
structured=(b'function point(){return [x+y,z];}\n'*2048)[:65536]
density=bytes(rng.choices(range(32),weights=range(1,33),k=32768))
small=b'kite kite kite kite'
def stats(xs):
 s=sorted(xs);return dict(ratio=statistics.median(s),interval=[s[4],s[14]],wins=sum(x<1 for x in s))
def stream(q,strategy=zlib.Z_DEFAULT_STRATEGY,level=6):
 c=zlib.compressobj(level,zlib.DEFLATED,zlib.MAX_WBITS,8,strategy);return c.compress(q)+c.flush()
cases={'dynamic_long':(stream(structured),structured,4),'dynamic_density':(stream(density),density,4),'fixed_density':(stream(density,zlib.Z_FIXED),density,4),'stored':(stream(density,level=0),density,8),'tiny':(stream(small,zlib.Z_FIXED),small,32)}
def timed(src,mode,body,n,reps,extra=()):
 (b/'perf.in').write_bytes(body);(b/'perf.out').unlink(missing_ok=True)
 if src=='inflate_clock': args=['perf.in',str(reps),'1048576','perf.out']
 else: args=['perf.in',str(n),str(reps),extra[0],'perf.out',str(extra[1])]
 vals=list(map(int,run('taskset','-c',str(cpu),b/f'{src}-{mode}',*args).split()))
 return vals,(b/'perf.out').read_bytes()
res={}
with (w/'bench.csv').open('w') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','round','order','role','ns_total','reps'])
 for name,(payload,expected,reps) in cases.items():
  samples=[]
  for r in range(-2,19):
   todo=['off','repeat','on'];perf.shuffle(todo);row={}
   for order,role in enumerate(todo):
    vals,actual=timed('inflate_clock','off' if role=='repeat' else role,payload,len(expected),reps)
    assert vals[1:]==[0,-1] and vals[0]>0 and actual==expected,(name,role,vals)
    row[role]=vals[0]/reps
    if r>=0:writer.writerow([name,r,order,role,vals[0],reps])
   if r>=0:samples.append(row)
  res[name]=dict(off_ns=statistics.median(x['off'] for x in samples),on_ns=statistics.median(x['on'] for x in samples),ratio=stats([x['on']/x['off'] for x in samples]),aa=stats([x['repeat']/x['off'] for x in samples]))
# malformed inputs are correctness controls, no speed claim
for payload in (cases['dynamic_density'][0][:-1],cases['dynamic_density'][0][:-4],b'bad'):
 a=timed('inflate_clock','off',payload,0,1);c=timed('inflate_clock','on',payload,0,1)
 assert a[0][1:]==c[0][1:] and a[0][1]!=0 and a[1]==c[1]
print(json.dumps(dict(cpu=cpu,meta=meta,cases=res,smoke=14,negative=3,measured=285,warmups=30),indent=2))
