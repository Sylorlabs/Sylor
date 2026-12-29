from pathlib import Path
import subprocess,os,struct,random,json,statistics,zlib,csv,hashlib
w=Path(__file__).resolve().parent;b=w/'zag-poc';cpu=min(os.sched_getaffinity(0))
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
assert (b/'trace_replay-on').is_file()
run('gcc','-O3','-march=native','-flto','-std=c17',w/'trace_replay.c','-o','trace_replay-c17')
run('g++','-O3','-march=native','-flto','-std=c++20','-x','c++',w/'trace_replay.c','-o','trace_replay-cpp20')
rng=random.Random(260728)
structured=(b'function point(){return [x+y,z];}\n'*2048)[:65536]
density=bytes(rng.choices(range(32),weights=range(1,33),k=32768))
def capture(expected):
 (b/'trace-input').write_bytes(zlib.compress(expected))
 rows=run(b/'match-trace','trace-input','1','1048576','trace-output').decode().splitlines()
 assert list(map(int,rows[-2:]))==[0,-1] and (b/'trace-output').read_bytes()==expected
 matches=[tuple(map(int,r.split()[1:])) for r in rows[:-3] if r.startswith('match ')]
 assert len(matches)==len(rows)-3
 out=bytearray();ops=[];cap=256
 def append(v):
  nonlocal cap
  if len(out)==cap:cap*=2
  out.append(v)
 for start,before,d,n in matches:
  assert len(out)<=start and 0<d<=start and 3<=n<=258 and start+n<=len(expected)
  while len(out)<start:
   v=expected[len(out)];ops.append((0,v,0));append(v)
  assert cap==before
  ops.append((d,n,int(start+n<=cap)))
  for _ in range(n):append(out[-d])
 while len(out)<len(expected):
  v=expected[len(out)];ops.append((0,v,0));append(v)
 assert out==expected
 return b''.join(struct.pack('<3q',*x) for x in ops),len(ops)
def stat(xs):
 s=sorted(xs);return dict(ratio=statistics.median(s),interval=[s[4],s[14]],wins=sum(x<1 for x in s))
perf=random.Random(865451);result={}
with (w/'trace.csv').open('w') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','plan','round','order','role','ns_total','reps'])
 for name,(expected,reps) in {'long':(structured,128),'density':(density,32),'tiny':(b'kite kite kite kite',512)}.items():
  payload,n=capture(expected);(b/'replay-input').write_bytes(payload)
  for plan in ('legacy','staged'):
   samples=[]
   for r in range(-2,19):
    todo=['off','repeat','on','c17','cpp20'];perf.shuffle(todo);row={}
    for order,role in enumerate(todo):
     ns=int(run('taskset','-c',str(cpu),b/f'trace_replay-{"off" if role=="repeat" else role}','replay-input',str(len(expected)),str(reps),plan,'replay-output',str(n)))
     assert ns>0 and (b/'replay-output').read_bytes()==expected
     row[role]=ns/reps
     if r>=0:writer.writerow([name,plan,r,order,role,ns,reps])
    if r>=0:samples.append(row)
   result[name+'_'+plan]={'ops':n,'payload_hash':hashlib.sha256(payload).hexdigest(),'ns':{k:statistics.median(x[k] for x in samples) for k in todo},'on_off':stat([x['on']/x['off'] for x in samples]),'aa':stat([x['repeat']/x['off'] for x in samples]),'on_cpp':stat([x['on']/x['cpp20'] for x in samples]),'on_c':stat([x['on']/x['c17'] for x in samples])}
print(json.dumps(dict(cpu=cpu,cases=result,measured=570,warmups=60),indent=2))
