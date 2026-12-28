#!/usr/bin/env python3
"""Paired runtime of emitted Sylor frontend only, after independent oracle."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, random, select, statistics, subprocess, time
from pathlib import Path
import verify

CASES=(*verify.FROZEN,"qualified","empty","variant-extra")
OWN_D=Path(__file__).resolve().parent

def run_full(exe,source):
    q=subprocess.run([exe,source],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45)
    verify.require(q.stderr==b"",("parser stderr",exe,source,q.stderr[:200]))
    return q.stdout

def run_short(exe,source,expected):
    start=time.perf_counter_ns()
    p=subprocess.Popen([exe,source],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    fd=os.pidfd_open(p.pid)
    poll=select.poll()
    poll.register(fd,select.POLLIN)
    try:
        ready=bool(poll.poll(30000))
        if not ready:
            try: p.kill()
            except ProcessLookupError: pass
        _,rc,usage=os.wait4(p.pid,0)
        ns=time.perf_counter_ns()-start
        p.returncode=os.waitstatus_to_exitcode(rc)
        so,se=p.stdout.read(),p.stderr.read()
    finally:
        os.close(fd)
        p.stdout.close()
        p.stderr.close()
    verify.require(ready and p.returncode==0 and so==expected and se==b"",
                   ("runtime summary mismatch",exe,source,ready,p.returncode,so[:160],se[:160]))
    return (ns,round((usage.ru_utime+usage.ru_stime)*1e9),
            round(usage.ru_utime*1e9),round(usage.ru_stime*1e9))

def check_inputs(inputs):
    for path,fingerprint in inputs.items():
        verify.require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==fingerprint,
                       ("runtime input changed",path))

def summary(pairs,index,seed):
    pools=[[b[index]/a[index] for first,a,b in pairs if first==x] for x in ("base","tag")]
    samples=[ratio for gp in pools for ratio in gp]
    rng=random.Random(seed+43+index)
    bootstrap=sorted(statistics.median(sum([rng.choices(g,k=len(g)) for g in pools],[])) for _ in range(4000))
    return {
      "base_median":statistics.median(x[1][index] for x in pairs),
      "tag_median":statistics.median(x[2][index] for x in pairs),
      "median_paired_ratio":statistics.median(samples),
      "observed_upper95_paired_ratio":bootstrap[3799],
      "strict_tag_wins":sum(v<1.0 for v in samples),
    }

p=argparse.ArgumentParser(description=__doc__)
for k in ("root","fixtures","out","base-trace","tag-trace","base-timed","tag-timed"):
    p.add_argument(f"--{k}",type=Path,required=True)
p.add_argument("--cpu",type=int,required=True)
p.add_argument("--case",choices=CASES,action="append")
p.add_argument("--pairs",type=int,default=16)
p.add_argument("--tiny-batch",type=int,default=12)
p.add_argument("--seed",type=int,default=1729)
p.add_argument("--check-only",action="store_true")
p.add_argument("--reuse-preflight",type=Path,help="reuse exact same ELF/runtime bytes and revalidate previously captured traces")
p.add_argument("--aa",action="store_true",help="permit identical executables for A/A calibration only")
a=p.parse_args()
if a.pairs<4 or a.pairs%2 or a.tiny_batch<1:
    p.error("even pair count at least four; positive tiny batch")
cases=a.case or CASES
verify.require(len(set(cases))==len(cases),"duplicated case")
root,fixtures,out=a.root.resolve(),a.fixtures.resolve(),a.out.resolve()
verify.require(not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out),
               "new output directory outside checkout required")
exe={(mode,instrumentation):getattr(a,f"{mode}_{instrumentation}").resolve()
     for mode in ("base","tag") for instrumentation in ("trace","timed")}
digests={"/".join(k):hashlib.sha256(v.read_bytes()).hexdigest() for k,v in exe.items()}
for inst in ("trace","timed"):
    identical=digests[f"base/{inst}"]==digests[f"tag/{inst}"]
    verify.require(identical==a.aa,
                   ("A/A needs identical ELFs and a candidate needs distinct ELFs",inst,a.aa))
pre=a.reuse_preflight.resolve() if a.reuse_preflight else None
if pre is not None:
    prior=json.loads((pre/"manifest.json").read_text())
    verify.require(prior["sha256"]==digests and prior["aa_control"]==a.aa,
                   "reused preflight belongs to different ELF bytes or A/A mode")
os.sched_setaffinity(0,{a.cpu})
out.mkdir(parents=True)
manifest={"executables":{"/".join(k):str(v) for k,v in exe.items()},"sha256":digests,
          "affinity":[a.cpu],"seed":a.seed,"pairs":a.pairs,"tiny_batch":a.tiny_batch,
          "aa_control":a.aa,"reuse_preflight":str(pre) if pre else None,"scope":"fresh child startup + actual parser reading main/imports + constant-size summary only"}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
src={}
witness={}
protected={}
for name in cases:
    src[name]=(root/verify.FROZEN[name][0] if name in verify.FROZEN else
               fixtures/{"qualified":"qualified-root.syl","empty":"empty.syl","variant-extra":"variant-extra.syl"}[name])
    files={}
    for k,frontend in exe.items():
        dest=(pre or out)/(".".join((name,*k))+ ".stdout")
        if pre is None:
            dest.write_bytes(run_full(frontend,src[name]))
        files[k]=dest
    evidence=verify.compare(name,root,fixtures,files[("base","trace")],files[("base","timed")],
                            files[("tag","trace")],files[("tag","timed")])
    if pre is not None:
        previous=json.loads((pre/f"{name}.oracle.json").read_text())
        verify.require(previous==json.loads(json.dumps(evidence)),
                       ("validated trace/input witness changed since preflight",name))
    check_inputs(evidence["module_inputs_sha256"] | evidence["resource_inputs_sha256"])
    protected |= evidence["module_inputs_sha256"] | evidence["resource_inputs_sha256"]
    (out/f"{name}.oracle.json").write_text(json.dumps(evidence,indent=2)+"\n")
    witness[name]=evidence["timed_stdout"].encode()
    print("preflight",name,evidence["counts"],"direct",evidence["direct"],"clones",evidence["clones"],flush=True)
if a.check_only: raise SystemExit(0)

# One full warmup in each mode. A batch sums independent fresh processes, not
# repeating parses inside the arena (no change in allocation/lifetime shape).
for name in cases:
    for mode in ("base","tag"):
        run_short(exe[(mode,"timed")],src[name],witness[name])

rng=random.Random(a.seed); schedule=[]
for name in cases:
    order=["base","tag"]*(a.pairs//2)
    rng.shuffle(order)
    schedule += [(name,index,first) for index,first in enumerate(order)]
rng.shuffle(schedule)
fields=("wall_ns","cpu_ns","user_ns","sys_ns")
bycase={name:[] for name in cases}
with (out/"process.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(("case","pair","first","mode","sample",*fields))
    for name,i,first in schedule:
        mode2=("tag" if first=="base" else "base")
        group={}
        n=(a.tiny_batch if name in ("empty","qualified","variant-extra") else 1)
        for mode in (first,mode2):
            samples=[run_short(exe[(mode,"timed")],src[name],witness[name]) for _ in range(n)]
            for j,r in enumerate(samples): w.writerow((name,i,first,mode,j,*r))
            group[mode]=tuple(sum(s[k] for s in samples) for k in range(len(fields)))
        bycase[name].append((first,group["base"],group["tag"]))
        f.flush()
check_inputs(protected)
results={}
for name,pairs in bycase.items():
    results[name]={m:summary(pairs,i,a.seed) for i,m in enumerate(fields)
                   if all(base[i]>0 for _,base,_ in pairs)}
(out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
