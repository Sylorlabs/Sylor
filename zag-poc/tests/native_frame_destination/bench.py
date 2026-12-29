from pathlib import Path
import subprocess,os,struct,json,statistics,csv,random
w=Path(__file__).resolve().parent;b=w/'zag-poc';cpu=min(os.sched_getaffinity(0))
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
meta={}
for src in ('http_clock','huffman_clock'):
 for m in ('off','on'):
  p=b/f'{src}-{m}';r=b/(p.name+'.records')
  a,n,c=map(int,run(w/'driver',src+'.syl',r,p,m,'unchecked').split())
  assert r.stat().st_size==48*n
  meta[p.name]={'raw':a,'selected':n,'code':c}
def http(n):
 names=[('Host','example.test'),('Content-Length','4')]+[(f'X-Note-{i}',f'value-{i}') for i in range(n-2)]
 raw=b'POST /local HTTP/1.1\r\n'
 want=[]
 for k,v in names:
  offset=len(raw);wire=f'{k}: {v}\r\n'.encode()
  want.extend([k,v,str(offset),str(offset+len(k)+2)]);raw+=wire
 raw+=b'\r\nbody';(b/'http.in').write_bytes(raw)
 return want
def huff(n):
 out=[]
 for k in range(1<<n):
  out.extend((str(int(f'{k:0{n}b}'[::-1],2)),str(n)))
 return out
def stat(a):
 a=sorted(a);return dict(ratio=statistics.median(a),interval=[a[4],a[14]],wins=sum(x<1 for x in a))
rng=random.Random(716493);res={}
with (w/'pairs.csv').open('w') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','round','role','ns_total','reps'])
 for src,num,reps in [('http_clock',2,256),('http_clock',8,192),('http_clock',32,96),('huffman_clock',1,512),('huffman_clock',4,256),('huffman_clock',8,64)]:
  want=http(num) if src=='http_clock' else huff(num)
  args=['http.in',str(reps),str(num)] if src=='http_clock' else [str(num),str(reps)]
  result=[]
  for r in range(-2,19):
   order=['off','repeat','on'];rng.shuffle(order);row={}
   for role in order:
    m='off' if role=='repeat' else role
    wire=run('taskset','-c',str(cpu),b/f'{src}-{m}',*args).decode().splitlines()
    assert wire[1:]==want,(src,num,role,wire[:12],want[:12])
    ns=int(wire[0]);assert ns>0
    row[role]=ns/reps
    if r>=0:writer.writerow([f'{src}-{num}',r,role,ns,reps])
   if r>=0:result.append(row)
  res[f'{src}-{num}']={'off_ns':statistics.median(p['off'] for p in result),'on_ns':statistics.median(p['on'] for p in result),'ratio':stat([p['on']/p['off'] for p in result]),'aa':stat([p['repeat']/p['off'] for p in result])}
print(json.dumps(dict(cpu=cpu,measured=342,warmup=36,meta=meta,cases=res),indent=2))
