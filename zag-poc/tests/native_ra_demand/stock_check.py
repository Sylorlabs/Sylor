from pathlib import Path
import os,subprocess,random,statistics,json,csv
w=Path(__file__).resolve().parent;cpu=min(os.sched_getaffinity(0));rng=random.Random(92838)
out=w/'runs/out'
def run(name,role,reps):
 ref=w/'runs'/f'{name}.stock';raw=w/'captures'/f'{name}.records.raw'
 binary='driver-stock' if role=='stock' else 'driver-final'
 mode='fused' if role=='fused' else 'off'
 v=list(map(int,subprocess.check_output(['taskset','-c',str(cpu),str(w/binary),str(raw),str(out),mode,str(reps),str(ref)],timeout=90).split()))
 assert len(v)==2 and v[0]>0 and out.read_bytes()==ref.read_bytes()
 return v
def stat(v):
 z=sorted(v);return dict(ratio=statistics.median(z),interval=[z[3],z[9]],wins=sum(x<1 for x in z))
r={}
with (w/'stock-pairs.csv').open('w') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','round','order','role','cpu_ns','wall_ns','reps'])
 for name,reps in [('parse-test',1),('x86-test',1),('http1_wire-off-unchecked',3)]:
  data=[]
  for i in range(-2,13):
   roles=['stock','off','fused'];rng.shuffle(roles);z={}
   for j,m in enumerate(roles):
    v=run(name,m,reps);z[m]=v[0]/reps
    if i>=0:writer.writerow([name,i,j,m,*v,reps])
   if i>=0:data.append(z)
  r[name]=dict(median={m:statistics.median(q[m] for q in data) for m in roles},
               off_stock=stat([q['off']/q['stock'] for q in data]),fused_stock=stat([q['fused']/q['stock'] for q in data]))
print(json.dumps(dict(cpu=cpu,records_exact=True,measured=117,results=r),indent=2))
