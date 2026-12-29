from pathlib import Path
import subprocess,sys,os,random,statistics,json,csv,hashlib
w=Path(__file__).resolve().parent;cpu=min(os.sched_getaffinity(0));rng=random.Random(728629)
d=w/'runs';d.mkdir(exist_ok=True)
empty=d/'empty';empty.write_bytes(b'')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(binary,raw,out,mode,reps,ref):
 v=list(map(int,subprocess.check_output(['taskset','-c',str(cpu),str(binary),str(raw),str(out),mode,str(reps),str(ref)],timeout=90).split()))
 assert len(v)==2 and 0<v[0]<=v[1]*2,(raw,mode,v)
 if ref.stat().st_size:assert out.read_bytes()==ref.read_bytes(),(raw,mode)
 return v
def stats(xs):
 v=sorted(xs);return dict(ratio=statistics.median(v),interval=[v[4],v[14]],wins=sum(x<1 for x in v))
results={};total=0;warm=0
with (w/'pairs.csv').open('w') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','round','order','role','cpu_total_ns','wall_total_ns','reps'])
 for raw in sorted((w/'captures').glob('*.records.raw')):
  name=raw.name.removesuffix('.records.raw');ref=d/(name+'.stock');out=d/'out'
  run(w/'driver-stock',raw,ref,'off',1,empty)
  mdata={}
  pre={}
  for role in ('off','on','fused'):pre[role]=run(w/'driver-final',raw,out,role,1,ref)
  before=sha(raw)
  if name=='abstract-controls':
   results[name]={'records':raw.stat().st_size//48,'output_records':ref.stat().st_size//48,'input_sha':before,'output_sha':sha(ref),'compile_only':True};continue
  # Calibration discarded; exact reference compared for every repeated output.
  reps=max(1,min(1024,round(24_000_000/max(1,pre['off'][0]))))
  data=[]
  for r in range(-2,19):
   roles=['off','repeat','on','fused'];rng.shuffle(roles);row={}
   for order,role in enumerate(roles):
    v=run(w/'driver-final',raw,out,'off' if role=='repeat' else role,reps,ref)
    row[role]=(v[0]/reps,v[1]/reps)
    if r>=0:writer.writerow([name,r,order,role,*v,reps]);total+=reps
    else:warm+=reps
   if r>=0:data.append(row)
  assert sha(raw)==before
  record=dict(records=raw.stat().st_size//48,output_records=ref.stat().st_size//48,input_sha=before,output_sha=sha(ref),reps=reps)
  for ix,clock in enumerate(('cpu','wall')):
   record[clock]=dict(medians={role:statistics.median(row[role][ix] for row in data) for role in roles},
       demand_off=stats([row['on'][ix]/row['off'][ix] for row in data]),
       fused_off=stats([row['fused'][ix]/row['off'][ix] for row in data]),
       fused_demand=stats([row['fused'][ix]/row['on'][ix] for row in data]),
       aa=stats([row['repeat'][ix]/row['off'][ix] for row in data]))
  results[name]=record; print(name, 'reps',reps,'fused cpu',record['cpu']['fused_off'],file=sys.stderr,flush=True)
print(json.dumps(dict(cpu=cpu,measured_passes=total,warmup_passes=warm,cases=results),indent=2))
