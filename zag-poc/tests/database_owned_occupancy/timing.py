from pathlib import Path
from hashlib import sha256
import csv,json,os,random,statistics,struct,subprocess,sys

pin,work=(Path(x).resolve() for x in sys.argv[1:3])
cpu=int(sys.argv[3])
here=Path(__file__).resolve().parent
commit='b287e04fe118595f577f877fae29f70bb87a8133'
def run(*args):
    return subprocess.run(args,cwd=work,check=True,capture_output=True,timeout=45).stdout
assert cpu in os.sched_getaffinity(0)
assert run('git','-C',pin,'rev-parse','HEAD').decode().strip()==commit
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
for stem in ('database_kv','database_memory','rt'):
    name=stem+'.syl'
    (work/name).write_bytes(run('git','-C',pin,'show',commit+':zag-poc/std/'+name))
for name in ('occupancy.syl','bench.syl'):
    (work/name).write_bytes((here/name).read_bytes())
t=(here/'engine.syl').read_text()
engine=[]
for role, prefix, mask in [('stock','memory_kv_',''),('bitmap','occ_','bits,')]:
    s=t.replace('ROLE',role)
    for op,args in [('FIND','key'),('GET','key,&value'),('PUT','key,ops[at+2]'),('DELETE','key')]:
        m=mask.replace('bits','bits.*') if op in ('FIND','GET') else mask
        s=s.replace(op,prefix+op.lower()+'(db,'+m+args+')')
    engine.append(s)
(work/'engine_generated.syl').write_text('\n'.join(engine))
opts=['--strict','--cpu','native','--no-analyze','--no-zagd','--no-foreground-cache']
try:
    run(pin/'znc','build','bench.syl',*opts,'-o','sylor')
except subprocess.CalledProcessError as e:
    sys.exit((e.stdout+e.stderr).decode())
for exe,cc,std in [('c17','gcc','c17'),('cpp20','g++','c++20')]:
    run(cc,'-O3','-march=native','-flto','-std='+std,here/'control.c','-o',exe)

rng=random.Random(190227)
stride=4294967297
def pack(v):
    return struct.pack(f'<{len(v)}q',*v)
def oracle(cap,active,ops):
    slots=[(i*stride,-i*stride,1) if i in active else (0,0,0) for i in range(cap)]
    out=[]
    probes=key_reads=free_probes=0
    for op,k,v in ops:
        i=-1
        for at,(key,val,used) in enumerate(slots):
            probes+=1
            if used:
                key_reads+=1
                if key==k:
                    i=at
                    break
        value=0
        if op==0:
            result=i
        elif op==1:
            result=int(i<0)
            if i>=0:value=slots[i][1]
        elif op==2:
            if i<0:
                if all(slot[2] for slot in slots):
                    result=3
                else:
                    i=next(j for j,s in enumerate(slots) if not s[2])
                    free_probes+=i+1
                    result=0
            else:
                result=0
            if i>=0:slots[i]=(k,v,1)
        else:
            result=int(i<0)
            if i>=0:slots[i]=(0,0,0)
        out.extend((result,value))
    out.extend((sum(s[2] for s in slots),1,0))
    for s in slots:out.extend(s)
    return pack(out),dict(stock_find_occupancy_inspections=probes,shared_ordered_key_reads=key_reads,
                         stock_first_free_slot_inspections=free_probes)
stats={}
rounds=15
with (work/'pairs.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(('fixture','round','language','mode','ns','setup_ns'))
    for name,cap,active in [('sparse',64,{0,17,34,63}),('dense',64,set(range(64))),
                            ('tiny',2,{0,1}),('churn',64,set(range(64)))]:
        ops=[]
        for i in range(16384):
            k=rng.choice(sorted(active))*stride if rng.getrandbits(1) else (0-rng.randrange(1,1000))*stride
            op=rng.randrange(2)
            if name=='churn':
                op=rng.randrange(4)
                k=rng.randrange(-32,96)*stride
            ops.append((op,k,rng.randrange(-(1<<58),1<<58)))
        expected,work_count=oracle(cap,active,ops)
        bits=sum(1<<i for i in active)
        (work/'input').write_bytes(pack([bits if bits<1<<63 else bits-(1<<64)]+[v for op in ops for v in op]))
        all_samples={k:[] for k in ['sylor','c17','cpp20']}
        for r in range(-2,rounds):
            langs=list(all_samples)
            rng.shuffle(langs)
            for lang in langs:
                modes=['stock','bitmap','stock-repeat']
                rng.shuffle(modes)
                p={}
                for mode in modes:
                    ns,setup=map(int,run('taskset','-c',str(cpu),work/lang,'input',str(cap),name,mode,'out').split())
                    assert (work/'out').read_bytes()==expected,(name,lang,mode)
                    assert ns>0 and setup>0,(name,lang,mode)
                    if r>=0:
                        writer.writerow((name,r,lang,mode,ns,setup))
                        p[mode]=(ns,setup)
                if r>=0:all_samples[lang].append(p)
        stat={}
        def ratio(seq):
            x=sorted(seq)
            return [round(statistics.median(x),4),round(x[3],4),round(x[11],4)]
        for lang,samples in all_samples.items():
            stat[lang]=dict(stock_ns=int(statistics.median(x['stock'][0] for x in samples)),
                            bitmap_ns=int(statistics.median(x['bitmap'][0] for x in samples)),
                            setup_stock_ns=int(statistics.median(x['stock'][1] for x in samples)),
                            setup_bitmap_ns=int(statistics.median(x['bitmap'][1] for x in samples)),
                            bitmap_ratios=ratio(x['bitmap'][0]/x['stock'][0] for x in samples),
                            same_route_ratios=ratio(x['stock-repeat'][0]/x['stock'][0] for x in samples))
        cross=ratio(s['bitmap'][0]/c['bitmap'][0] for s,c in zip(all_samples['sylor'],all_samples['cpp20']))
        stats[name]=dict(operations=len(ops),capacity=cap,out_sha256=sha256(expected).hexdigest(),
                         logical_work=work_count,sylor_to_cpp_bitmap_ratios=cross,results=stat)
print(json.dumps(dict(pin=commit,cpu=cpu,gcc=run('gcc','-dumpfullversion').decode().strip(),
                      rounds=rounds,exact_runs=9*rounds*len(stats),cases=stats),indent=2))
