import array,csv,math,os,random,statistics,subprocess,sys,time
from pathlib import Path
os.sched_setaffinity(0,{int(sys.argv[1])})
root=Path(sys.argv[2]).resolve()
paths=[root/s for s in ('native','x87','libm','x87_call')]
gold=array.array('d')
for j in range(33):
    phase=0.
    for i in range(16384-(j%11)):
        gold.append(.5*math.sin(phase))
        phase+=(73+j*37)*.0001
for p in paths:
    actual=array.array('d')
    actual.frombytes(subprocess.check_output([p],timeout=5))
    assert len(actual)==len(gold)
    assert all(math.isfinite(x) and abs(x-y)<2e-15 for x,y in zip(actual,gold))
    print(f'{p.name}: {len(actual)} checked, max error {max(abs(x-y) for x,y in zip(actual,gold))}')
rng=random.Random(61)
rows=[]
with open(os.devnull,'wb') as sink:
    for _ in range(3):
        for p in paths: subprocess.run([p],stdout=sink,stderr=subprocess.PIPE,check=True,timeout=5)
    for n in range(11):
        order=paths[:]; rng.shuffle(order)
        for p in order:
            before=time.perf_counter_ns()
            subprocess.run([p],stdout=sink,stderr=subprocess.PIPE,check=True,timeout=5)
            rows.append((n,p.name,time.perf_counter_ns()-before))
with open('paired.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(('round','binary','wall_ns'));w.writerows(rows)
for p in paths:
    print(f'{p.name}: median {statistics.median(v for _,k,v in rows if k==p.name)/1e6:.3f} ms')
for control in ('x87','x87_call','libm'):
    byround=[{k:v for n,k,v in rows if n==r} for r in range(11)]
    print(f'{control}: paired Zag/C++ median {statistics.median(d["native"]/d[control] for d in byround):.3f}x')
