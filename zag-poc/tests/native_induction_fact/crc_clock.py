"""Paired full-CRC timing with exact final result; pass verified replay scratch and CPU."""
import csv,json,random,statistics,subprocess,sys,zlib
from pathlib import Path
from hashlib import sha256
w=Path(sys.argv[1]).resolve()
cpu=sys.argv[2]
b=w/'zag-poc'
here=Path(__file__).resolve().parent
def run(*cmd):
    return subprocess.check_output(cmd,cwd=b,timeout=40)
def stat(v):
    s=sorted(v)
    return [round(statistics.median(s),5),round(s[4],5),round(s[14],5),sum(x<1 for x in s)]
(b/'crc_clock.syl').write_bytes((here/'crc_clock.syl').read_bytes())
meta={}
for role in ('off','on'):
    p=b/f'clock-{role}'
    r=run(w/'driver','crc_clock.syl',p.name+'.records',p,role,'unchecked')
    meta[role]=dict(counts=list(map(int,r.split())),sha256=sha256(p.read_bytes()).hexdigest())
run('g++','-std=c++20','-O3','-march=native','-flto','-x','c++',here/'crc_reference.c','-o','clock-cpp')
meta['cpp']=dict(gcc=run('g++','-dumpfullversion').decode().strip(),sha256=sha256((b/'clock-cpp').read_bytes()).hexdigest())
rng=random.Random(244319)
cases={'tiny9':(b'123456789',128),'128k_dense':(rng.randbytes(131072),3),'32k_zero':(bytes(32768),7)}
timings={}
with (w/'crc-pairs.csv').open('w') as f:
    wr=csv.writer(f,lineterminator='\n');wr.writerow(['case','round','order','role','ns_total','reps'])
    for name,(data,reps) in cases.items():
        (b/'clock-input').write_bytes(data)
        expected=zlib.crc32(data)
        samples=[]
        for r in range(-2,19):
            roles=['off','repeat','on','cpp'];rng.shuffle(roles)
            row={}
            for order,role in enumerate(roles):
                t,value=map(int,run('taskset','-c',cpu,b/f'clock-{role if role in ("on","cpp") else "off"}','clock-input',str(reps)).split())
                assert t>0 and value==expected,(name,value,expected)
                if r>=0:wr.writerow([name,r,order,role,t,reps])
                row[role]=t/reps
            if r>=0:samples.append(row)
        timings[name]=dict(crc=expected,off_ns=statistics.median(s['off'] for s in samples),
                           on_ns=statistics.median(s['on'] for s in samples),
                           cpp_ns=statistics.median(s['cpp'] for s in samples),
                           on_cpp=stat([s['on']/s['cpp'] for s in samples]),on_off=stat([s['on']/s['off'] for s in samples]),aa=stat([s['repeat']/s['off'] for s in samples]))
model=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
print(json.dumps(dict(cpu=cpu,model=model,meta=meta,exact_measured=228,exact_warmup=24,timings=timings),indent=2))
