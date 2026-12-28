#!/usr/bin/env python3
"""Same executable/matched argv paired parser attribution, after real-mode counters."""
import argparse,csv,hashlib,json,os,random,select,statistics,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ("root","oracle","fixtures","existing_proof","emit","out"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=7)
p.add_argument("--pairs",type=int,default=16)
p.add_argument("--batch",type=int,default=12)
p.add_argument("--seed",type=int,default=1933)
a=p.parse_args()
assert a.pairs>=4 and a.pairs%2==0 and a.batch>0
root,oracle,fixtures,old,work,out=(getattr(a,k).resolve() for k in
    ("root","oracle","fixtures","existing_proof","emit","out"))
sys.path.insert(0,str(oracle))
import verify
os.sched_setaffinity(0,{a.cpu})
out.mkdir(exist_ok=False,parents=True)
modes=("base","memo")
cases={name:root/rec[0] for name,rec in verify.FROZEN.items()}
cases.update({"qualified":fixtures/"qualified-root.syl","empty":fixtures/"empty.syl","variant-extra":fixtures/"variant-extra.syl"})
exe={mode:work/(mode+".elf") for mode in ("trace","timed")}
hashes={k:verify.sha(x.read_bytes()) for k,x in exe.items()}
basepins=json.loads((work/"emission.json").read_text())
assert all(hashes[k]==basepins[k]["elf_sha256"] for k in hashes)
manifest={"input_path_per_pair_is_exact":True,"same_argv0_and_arg_width":True,"same_timed_elf":hashes["timed"],
    "counter_elf":hashes["trace"],"paired_argv_flags":modes,"cpu":a.cpu,"pairs":a.pairs,
    "tiny_batch":a.batch,"seed":a.seed,"common_prefix_initialization":True}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
proved={}
expected={}
all_inputs={}
for name,source in cases.items():
    proof=json.loads((old/f"{name}.oracle.json").read_text())
    base_trace=(old/f"{name}.base.trace.stdout").read_bytes()
    base_timed=(old/f"{name}.base.timed.stdout").read_bytes()
    assert len(base_timed)<200
    witnesses={}
    for mode in modes:
        q=subprocess.run([exe["trace"],source,mode],check=True,capture_output=True,timeout=55)
        d=proof["direct"]
        counts=(d,0) if mode=="base" else (0,d)
        expect=("PREFIX_COUNTS|%d|%d\n"%counts).encode()
        assert q.stdout==base_trace and q.stderr==expect,(name,mode,q.stderr[:256],expect)
        q0=subprocess.run([exe["timed"],source,mode],check=True,capture_output=True,timeout=35)
        assert q0.stdout==base_timed and q0.stderr==b"", (name,mode,q0.stdout,q0.stderr)
        witnesses[mode]=counts
    for f,digest in (proof["module_inputs_sha256"]|proof["resource_inputs_sha256"]).items():
        assert verify.sha(Path(f).read_bytes())==digest,f
        all_inputs[f]=digest
    proved[name]={"rows":proof["counts"][4],"direct":proof["direct"],"clones":proof["clones"],
        "trace_matches_original":True,"trace_sha256":verify.sha(base_trace),
        "summary_sha256":verify.sha(base_timed),"counter_legacy_memo":witnesses}
    expected[name]=base_timed
    print("checks",name,proved[name],flush=True)
for k in exe:
    bad=subprocess.run([exe[k],cases["empty"],"nope"],capture_output=True,timeout=30)
    assert (bad.returncode,bad.stdout,bad.stderr)==(3,b"",b""), (k,bad.returncode,bad.stdout,bad.stderr)
(out/"preflight.json").write_text(json.dumps(proved,indent=2)+"\n")

def sample(src,mode,want):
    now=time.perf_counter_ns()
    proc=subprocess.Popen([exe["timed"],src,mode],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    fd=os.pidfd_open(proc.pid)
    try:
        poll=select.poll()
        poll.register(fd,select.POLLIN)
        ready=bool(poll.poll(45000))
        if not ready:proc.kill()
        _,code,usage=os.wait4(proc.pid,0)
        ns=time.perf_counter_ns()-now
        proc.returncode=os.waitstatus_to_exitcode(code)
        so,se=proc.stdout.read(),proc.stderr.read()
        assert ready and proc.returncode==0 and so==want and se==b"", (mode,src,proc.returncode,so,se)
    finally:
        os.close(fd);proc.stdout.close();proc.stderr.close()
    return (ns,round((usage.ru_utime+usage.ru_stime)*1e9),round(usage.ru_utime*1e9),round(usage.ru_stime*1e9))

rng=random.Random(a.seed)
queue=[]
for name,src in cases.items():
    for mode in modes:sample(src,mode,expected[name])
    order=list(modes)*(a.pairs//2);rng.shuffle(order)
    queue.extend((name,i,mode) for i,mode in enumerate(order))
rng.shuffle(queue)
fields=("wall_ns","cpu_ns","user_ns","sys_ns")
paired={name:[] for name in cases}
with (out/"process.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(("case","pair","first","mode","sample",*fields))
    for name,i,first in queue:
        batch=a.batch if name in ("empty","qualified","variant-extra") else 1
        other=modes[1-modes.index(first)]
        group={}
        for mode in first,other:
            samples=[sample(cases[name],mode,expected[name]) for _ in range(batch)]
            for j,r in enumerate(samples):w.writerow((name,i,first,mode,j,*r))
            group[mode]=[sum(x[k] for x in samples)/batch for k in range(len(fields))]
        paired[name].append((first,group["base"],group["memo"]))
        f.flush()
for f,d in all_inputs.items():assert verify.sha(Path(f).read_bytes())==d,f
for k,v in hashes.items():assert verify.sha(exe[k].read_bytes())==v,k

stats={}
med=statistics.median
for name,pairs in paired.items():
    m={}
    for i,key in enumerate(fields):
        if min(old0[i] for _,old0,_ in pairs)<=0:continue
        pools=[[b[i]/a0[i] for first,a0,b in pairs if first==label] for label in modes]
        ratios=pools[0]+pools[1]
        draws=random.Random(a.seed+43+i)
        b=sorted(med(sum([draws.choices(g,k=len(g)) for g in pools],[])) for _ in range(4000))
        m[key]={"base_median_per_process_ns":med(a0[i] for _,a0,_ in pairs),
                "memo_median_per_process_ns":med(m0[i] for _,_,m0 in pairs),
                "paired_delta_median_per_process_ns":med(m0[i]-a0[i] for _,a0,m0 in pairs),
                "median_paired_ratio":med(ratios),"observed_upper95_paired_ratio":b[3799],
                "memo_wins":sum(r<1 for r in ratios),"pairs":len(ratios)}
    stats[name]=m
(out/"results.json").write_text(json.dumps(stats,indent=2)+"\n")
print(json.dumps({k:v["wall_ns"] for k,v in stats.items()},indent=2),flush=True)
