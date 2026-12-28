#!/usr/bin/env python3
"""Paired output-runtime experiment with an independent arithmetic oracle."""
import argparse,csv,hashlib,os,random,statistics,subprocess,time
from pathlib import Path

def oracle(n,shape,seed):
    result=n*(n-1)//2
    for start in range(0,n,128):
        block=start//128
        amount=min(128,n-start)
        v=seed+17*block
        if shape==2 or shape==1 and block%4==3:
            term=28*v+378
        elif shape==1 and block%4==2:
            term=v
        else:
            term=3
        result+=amount*term
    return result

def run(elf,n,shape,seed):
    before=time.perf_counter_ns()
    q=subprocess.run([elf,str(n),str(shape),str(seed)],capture_output=True,timeout=20)
    elapsed=time.perf_counter_ns()-before
    want=f'{oracle(n,shape,seed)}\n'.encode()
    if q.returncode or q.stdout!=want or q.stderr:
        raise RuntimeError((elf,n,shape,seed,q.returncode,q.stdout,q.stderr,want))
    return elapsed,q.stdout.decode().strip()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('base','snapshot','gcc_whole','gcc_selected','out'):
        p.add_argument(n,type=Path)
    p.add_argument('--sylor-cached',type=Path)
    p.add_argument('--cpu',type=int,default=4)
    a=p.parse_args()
    os.sched_setaffinity(0,{a.cpu})
    names=('base','snapshot','gcc_whole','gcc_selected')
    if a.sylor_cached: names+=('sylor_cached',)
    binaries={s:getattr(a,s).resolve() for s in names}
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    manifest=[f'cpu={a.cpu}']
    for name,elf in binaries.items():
        manifest.append(f'{name}={hashlib.sha256(elf.read_bytes()).hexdigest()}')
    (out/'manifest.txt').write_text('\n'.join(manifest)+'\n')
    vectors=[(n,s,k) for n in (1,127,128,129,511,512,513,601,20001) for s in range(3) for k in (1,60000)]
    for n,s,k in vectors:
        for e in binaries.values():run(e,n,s,k)
    print('untimed exact oracle checks',len(vectors)*len(binaries),flush=True)
    cases=[(n,s) for n in (1000001,3000001) for s in range(3)]
    for n,s in cases:
        for k in (5,19):
            for e in binaries.values():run(e,n,s,k)
    rng=random.Random(3981)
    tasks=[(n,s,i) for n,s in cases for i in range(12)]
    rng.shuffle(tasks)
    ratios={c:[] for c in cases}
    with (out/'runtime.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('n','shape','pair','position','seed','mode','elapsed_ns','checksum'))
        for n,s,i in tasks:
            order=list(names);rng.shuffle(order);seed=rng.randrange(1,60001)
            group={}
            for j,name in enumerate(order):
                ns,value=run(binaries[name],n,s,seed)
                w.writerow((n,s,i,j,seed,name,ns,value));f.flush()
                group[name]=ns
            ratios[n,s].append(group)
        for (n,s),r in ratios.items():
            print('scope',n,s,'pairs',len(r))
            comparisons=[('base','snapshot'),('gcc_whole','gcc_selected'),('snapshot','gcc_selected')]
            if a.sylor_cached: comparisons += [('snapshot','sylor_cached'),('sylor_cached','gcc_selected')]
            for x,y in comparisons:
                rs=[g[x]/g[y] for g in r]
                boot=sorted(statistics.median(rng.choices(rs,k=len(rs))) for _ in range(4000))
                print(x,y,'median_ms',*(statistics.median(g[k] for g in r)/1e6 for k in (x,y)),
                      'paired speedup/central90/wins',statistics.median(rs),boot[199],boot[3799],sum(z>1 for z in rs))
if __name__=='__main__':main()
