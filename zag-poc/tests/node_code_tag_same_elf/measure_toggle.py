#!/usr/bin/env python3
"""Matched one-byte same-ELF copy toggle with interleaved full/full A/A."""
import argparse,csv,json,os,random,select,statistics,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ("root","oracle","fixtures","existing_proof","work","out"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=7)
p.add_argument("--pairs",type=int,default=16)
p.add_argument("--tiny-batch",type=int,default=12)
p.add_argument("--seed",type=int,default=2339)
a=p.parse_args()
root,oracle,fixtures,old,work,out=(getattr(a,k).resolve() for k in
    ("root","oracle","fixtures","existing_proof","work","out"))
sys.path.insert(0,str(oracle))
import verify
assert a.pairs>=4 and a.pairs%2==0 and a.tiny_batch>0
os.sched_setaffinity(0,{a.cpu})
emit=work/"verified"
machine=(emit/"machine.log").read_text()
assert "pristine without counters" in machine and "trim payload reads 0" in machine
out.mkdir(exist_ok=False,parents=True)
cases={name:root/rec[0] for name,rec in verify.FROZEN.items()}
cases.update({"qualified":fixtures/"qualified-root.syl","empty":fixtures/"empty.syl","variant-extra":fixtures/"variant-extra.syl"})
exe={kind:emit/(kind+".elf") for kind in ("trace","timed")}
hashes={k:verify.sha(x.read_bytes()) for k,x in exe.items()}
emission=json.loads((emit/"emission.json").read_text())
assert all(hashes[k]==emission[k]["sha256"] for k in hashes)
comparisons={"copy-vs-trim":("0","1"),"full-vs-full-aa":("2","3")}
manifest={"shared_timed_elf":hashes["timed"],"separate_counter_elf":hashes["trace"],
    "cpu":a.cpu,"pair_count_per_case_and_contrast":a.pairs,"tiny_batch":a.tiny_batch,
    "seed":a.seed,"comparisons":comparisons,"one_byte_modes_all":True,
    "scope":"fresh process startup, same executable, actual parser main/imports, constant-size summary"}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
facts={};expected={};inputs={}
for case,src in cases.items():
    proof=json.loads((old/f"{case}.oracle.json").read_text())
    protected=proof["module_inputs_sha256"]|proof["resource_inputs_sha256"]
    for part,sha in protected.items():assert verify.sha(Path(part).read_bytes())==sha,part
    assert str(src) in protected,(case,src)
    inputs|=protected
    same_trace=(old/f"{case}.base.trace.stdout").read_bytes()
    same_timed=(old/f"{case}.base.timed.stdout").read_bytes()
    assert len(same_timed)<200
    counts={}
    for flag in "0123":
        r=subprocess.run([exe["trace"],src,flag],capture_output=True,check=True,timeout=60)
        direct=proof["direct"]
        pair=(0,direct) if flag=="1" else (direct,0)
        assert r.stderr==("NT_RUNTIME|%d|%d\n"%pair).encode(),(case,flag,r.stderr,pair)
        assert r.stdout==same_trace,(case,flag,"ordered provenance mismatch",verify.sha(r.stdout))
        z=subprocess.run([exe["timed"],src,flag],capture_output=True,check=True,timeout=40)
        assert z.stdout==same_timed and z.stderr==b"", (case,flag,z.stdout,z.stderr)
        counts[flag]=pair
    facts[case]={"rows":proof["counts"][4],"direct":proof["direct"],"clones":proof["clones"],
        "trace_sha256":verify.sha(same_trace),"summary_sha256":verify.sha(same_timed),
        "full_trim_counts":counts}
    expected[case]=same_timed
    print("preflight",case,facts[case],flush=True)
for k in exe:
    q=subprocess.run([exe[k],cases["empty"],"9"],capture_output=True,timeout=10)
    assert (q.returncode,q.stdout,q.stderr)==(3,b"",b"")
(out/"preflight.json").write_text(json.dumps(facts,indent=2)+"\n")

def measure(source,flag,want):
    t=time.perf_counter_ns()
    proc=subprocess.Popen([exe["timed"],source,flag],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    fd=os.pidfd_open(proc.pid)
    try:
        poll=select.poll();poll.register(fd,select.POLLIN)
        ok=bool(poll.poll(45000))
        if not ok:proc.kill()
        _,rc,u=os.wait4(proc.pid,0)
        ns=time.perf_counter_ns()-t
        proc.returncode=os.waitstatus_to_exitcode(rc)
        o,e=proc.stdout.read(),proc.stderr.read()
        assert ok and proc.returncode==0 and o==want and e==b"",(source,flag,proc.returncode,o,e)
    finally:
        os.close(fd);proc.stdout.close();proc.stderr.close()
    return (ns,round((u.ru_utime+u.ru_stime)*1e9),round(u.ru_utime*1e9),round(u.ru_stime*1e9))

rng=random.Random(a.seed);queue=[]
for case,src in cases.items():
    for flag in "0123":measure(src,flag,expected[case])
    for contrast,modes in comparisons.items():
        order=list(modes)*(a.pairs//2);rng.shuffle(order)
        queue.extend((case,contrast,i,first) for i,first in enumerate(order))
rng.shuffle(queue)
fields=("wall_ns","cpu_ns","user_ns","sys_ns")
paired={(k,c):[] for k in cases for c in comparisons}
with (out/"process.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(("case","contrast","pair","first","flag","sample",*fields))
    for case,contrast,i,first in queue:
        modes=comparisons[contrast];other=modes[1-modes.index(first)]
        n=a.tiny_batch if case in ("empty","qualified","variant-extra") else 1
        group={}
        for flag in (first,other):
            vals=[measure(cases[case],flag,expected[case]) for _ in range(n)]
            for j,s in enumerate(vals):w.writerow((case,contrast,i,first,flag,j,*s))
            group[flag]=[sum(k[d] for k in vals)/n for d in range(len(fields))]
        paired[case,contrast].append((first,group[modes[0]],group[modes[1]]))
        f.flush()
for path,sha in inputs.items():assert verify.sha(Path(path).read_bytes())==sha,path
for kind,sha in hashes.items():assert verify.sha(exe[kind].read_bytes())==sha,kind
r={}
med=statistics.median
for (case,contrast),vals in paired.items():
    stats={}
    for i,key in enumerate(fields):
        if min(row[1][i] for row in vals)<=0:continue
        order={flag:[alt[i]/legacy[i] for first,legacy,alt in vals if first==flag] for flag in comparisons[contrast]}
        ratios=[v for b in order.values() for v in b]
        gen=random.Random(a.seed+41+i)
        boot=sorted(med(sum([gen.choices(g,k=len(g)) for g in order.values()],[])) for _ in range(4000))
        stats[key]={"base_median_per_process_ns":med(legacy[i] for _,legacy,_ in vals),
            "other_median_per_process_ns":med(alt[i] for _,_,alt in vals),
            "paired_delta_median_per_process_ns":med(alt[i]-legacy[i] for _,legacy,alt in vals),
            "median_paired_ratio":med(ratios),
            "paired_lower95":boot[199],"paired_upper95":boot[3799],
            "other_wins":sum(v<1 for v in ratios),"pairs":len(ratios),
            "median_paired_ratio_by_first_flag":{f:med(g) for f,g in order.items()}}
    r.setdefault(case,{})[contrast]=stats
(out/"results.json").write_text(json.dumps(r,indent=2)+"\n")
print(json.dumps({k:{c:s["wall_ns"] for c,s in v.items()} for k,v in r.items()},indent=2),flush=True)
