"""Final phase only; exact wire comparison per sample. Pass pinned zag-poc, scratch, CPU."""
import csv
import json
import random
import statistics
import struct
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

pin, work = map(lambda p: Path(p).resolve(), sys.argv[1:3])
cpu = sys.argv[3]
work.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent
commit = 'b287e04fe118595f577f877fae29f70bb87a8133'
def run(*args):
    p = subprocess.run(args, cwd=work, capture_output=True, timeout=45)
    if p.returncode:
        raise RuntimeError((args, p.stdout, p.stderr, p.returncode))
    return p.stdout
assert run('git','-C',pin,'rev-parse','HEAD').decode().strip() == commit
assert sha256((pin/'znc').read_bytes()).hexdigest() == '498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
(work/'run.syl').write_text((here/'observer.syl').read_text().split('fn mergesort_observe(')[0]+(here/'phase.syl').read_text())
run(pin/'znc','build','run.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','sylor')
run('gcc','-std=c17','-O3','-march=native','-flto',here/'phase.c','-o','c17')
run('g++','-std=c++20','-O3','-march=native','-flto','-x','c++',here/'phase.c','-o','cpp20')

def lcg(n):
    x=123456789
    for _ in range(n):
        x=(x*1664525+1013904223)&0xffffffff
        yield x-(1<<32) if x>>31 else x
rng=random.Random(881273)
fixture=[
    ('demo1000', list(lcg(1000)), 512, 64, False),
    ('tiny9', [0,-3,8,2,-4,8,1,1,0], 8, 128, False),
    ('large262144', list(lcg(262144)), 131072, 4, False),
    ('ordered65536', list(range(65536)),32768,8,False),
    ('odd_mismatch65537', [rng.randrange(-16,16) for _ in range(65537)],65536,8,True),
]
languages=['sylor','c17','cpp20']
rows={}
def interval(v):
    q=sorted(v)
    return [round(statistics.median(q),4),round(q[4],4),round(q[14],4),sum(x<1 for x in q)]
with (work/'phase.csv').open('w') as file:
    writer=csv.writer(file,lineterminator='\n')
    writer.writerow(['fixture','round','order','language','plan','ns_total','reps'])
    for name,data,m,reps,wrong in fixture:
        n=len(data)
        a=sorted(data[:m])+sorted(data[m:])
        reference=sorted(data)
        expected=[*reference[:5],*reference[-5:],1,int(not wrong)]
        if wrong: reference[n//2]=(1<<31)-1
        i,j,comparisons=0,m,0
        while i<m and j<n:
            comparisons+=1
            if a[i]<=a[j]: i+=1
            else: j+=1
        if name=='demo1000': assert comparisons==999
        expected.insert(0,comparisons)
        (work/'input').write_bytes(struct.pack(f'<{n*2}q',*a,*reference))
        samples=[]
        for r in range(-2,19):
            plans=[(l,p) for l in languages for p in ('base','repeat','stream')]
            rng.shuffle(plans)
            bucket={}
            for order,(lang,plan) in enumerate(plans):
                result=list(map(int,run('taskset','-c',cpu,work/lang,'input',str(n),str(m),plan,str(reps)).split()))
                assert result[1:]==expected and result[0]>0,(name,lang,plan,result,expected)
                if r>=0: writer.writerow([name,r,order,lang,plan,result[0],reps])
                bucket[lang,plan]=result[0]/reps
            if r>=0:samples.append(bucket)
        rows[name]={l:{'base_ns':statistics.median(s[l,'base'] for s in samples),
                       'stream_ns':statistics.median(s[l,'stream'] for s in samples),
                       'stream/base':interval([s[l,'stream']/s[l,'base'] for s in samples]),
                       'repeat/base':interval([s[l,'repeat']/s[l,'base'] for s in samples])} for l in languages}
        rows[name]['sylor/cpp20_stream']=interval([s['sylor','stream']/s['cpp20','stream'] for s in samples])
model=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
print(json.dumps(dict(cpu=cpu,model=model,gcc=run('gcc','-dumpfullversion').decode().strip(),pin=commit,
                      interval='median, sign lower, sign upper, wins (19 pairs)',fixtures=rows),indent=2))
