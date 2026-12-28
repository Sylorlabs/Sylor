#!/usr/bin/env python3
"""One bounded same-image 2×2 campaign, after exact protected gates."""
import argparse,csv,hashlib,json,os,random,resource,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("work",type=Path);p.add_argument("output",type=Path)
p.add_argument("--cpu",type=int,default=7)
a=p.parse_args(); work,output=(x.resolve() for x in (a.work,a.output))
os.sched_setaffinity(0,{a.cpu})
proof=json.loads((work/"check-proof.json").read_text())
machine=json.loads((work/"machine-proof.json").read_text())
assert not proof["failures"] and len(proof["traces"])==11 and proof["total_origins_per_flag"]>=70932
elf=work/"token-probe"
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(elf)==proof["elf_sha256"]==machine["elf_sha256"]
output.mkdir()
fixtures=work/"fixtures"
cases={}
stable_files={elf:sha(elf)}
for k,val in proof["traces"].items():
    for group in ("module_inputs_sha256","resource_inputs_sha256"):
        for path,digest in val["baseline"][group].items():
            pp=Path(path)
            assert stable_files.get(pp,digest)==digest
            stable_files[pp]=digest
# Distinguish independent source shapes and protected tiny/formatter cases.
for k in ("parser","encoder","x86","optimizer","qualified","empty","variant-extra","interp"):
    rec=proof["traces"][k]
    cases[k]=(Path(rec["path"]),"small",1 if k in ("parser","encoder","x86","optimizer") else 5,
              hashlib.sha256(rec["baseline"]["timed_stdout"].encode()).hexdigest())
cases["formatter"]=(fixtures/"format.syl","fmt",5,proof["formatter"]["format"]["stdout_sha256"])
stable_files[fixtures/"format.syl"]=sha(fixtures/"format.syl")
def inputs_match():
    return all(sha(f)==digest for f,digest in stable_files.items())
assert inputs_match()
modes=["00","10","01","11","20","21"]; opaque=list("ABCDEF")
rng=random.Random(28121934); flag_order=modes[:]; rng.shuffle(flag_order)
flags=dict(zip(opaque,flag_order))
row=(0,1,5,2,4,3)
lat=[[opaque[(x+b)%6] for x in row] for b in range(6)]
contrasts={
  "P_given_E0": {"10":1,"00":-1},
  "P_given_E1": {"11":1,"01":-1},
  "E_given_P0": {"01":1,"00":-1},
  "E_given_P1": {"11":1,"10":-1},
  "interaction_PE": {"11":1,"10":-1,"01":-1,"00":1},
  "AA": {"21":1,"20":-1},
}
rows=[]
def executed(role,path,flag,witness):
    u0=resource.getrusage(resource.RUSAGE_CHILDREN)
    t0=time.monotonic_ns()
    q=subprocess.run([elf,flag,role,path],capture_output=True,timeout=12)
    t1=time.monotonic_ns()
    u1=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert q.returncode==0 and not q.stderr and hashlib.sha256(q.stdout).hexdigest()==witness,(path,flag,q.returncode,q.stderr)
    return t1-t0,round((u1.ru_utime-u0.ru_utime)*1e9),round((u1.ru_stime-u0.ru_stime)*1e9)
with (output/"raw.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(("case","block","order","slot","repeat","wall_ns","user_ns","sys_ns"))
    tuning=list(cases);rng.shuffle(tuning)
    for key in tuning:
        path,role,reps,witness=cases[key]
        for label in opaque: executed(role,path,flags[label],witness) # excluded warmups
        orders=lat+lat
        rng.shuffle(orders)
        for block,slots in enumerate(orders):
            for position,label in enumerate(slots):
                for r in range(reps):
                    now=(key,block,position,label,r,*executed(role,path,flags[label],witness))
                    w.writerow(now);rows.append(now)
            f.flush()
        print("checked case",key,flush=True)
assert inputs_match()
def summarize(xs,seed):
    r=random.Random(seed)
    s=sorted(statistics.median(r.choices(xs,k=len(xs))) for _ in range(3000))
    return {"median":statistics.median(xs),"bootstrap90":[s[150],s[2849]],
            "negative_blocks":sum(x<0 for x in xs),"blocks":len(xs)}
stats={}
for ci,k in enumerate(cases):
    record={}
    groups={b:{mode:[r for r in rows if r[0]==k and r[1]==b and flags[r[3]]==mode] for mode in modes} for b in range(12)}
    for seed,(contrast,terms) in enumerate(contrasts.items()):
        info={}
        for i,field in ((5,"wall_ms"),(6,"user_ms")):
            means={b:{mode:statistics.mean(r[i] for r in rr)/1e6 for mode,rr in g.items()} for b,g in groups.items()}
            ds=[sum(terms[m]*x[m] for m in terms) for x in means.values()]
            info[field]=summarize(ds,ci*100+seed*10+i)
            if contrast!="interaction_PE":
                cand=next(m for m,w in terms.items() if w==1)
                ref=next(m for m,w in terms.items() if w==-1)
                before=[b for b in groups if groups[b][cand][0][2]<groups[b][ref][0][2]]
                after=[b for b in groups if b not in before]
                info[field]["order_strata"]={"candidate_first":{"n":len(before),"median":statistics.median([ds[b] for b in before])},
                  "reference_first":{"n":len(after),"median":statistics.median([ds[b] for b in after])}}
                ratio=[x[cand]/x[ref] for x in means.values()] if all(x[ref]>0 for x in means.values()) else []
                info[field]["paired_ratio"]=summarize(ratio,ci*100+seed*10+7) if ratio else None
        record[contrast]=info
    stats[k]=record
h={"elf_sha256":sha(elf),"check_proof_sha256":sha(work/"check-proof.json"),"machine_proof_sha256":sha(work/"machine-proof.json"),
   "raw_csv_sha256":sha(output/"raw.csv"),"cpu_model":next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
   "cpu":a.cpu,"private_order_key_after_campaign":flags,"rows":len(rows),"blocks_by_case":12,
   "scope":"fresh native frontend process, includes startup and file inputs, no diagnostics or counters enabled in timed role; ordinary 00 has shared scaffold; no release/default decision",
   "cases":{k:{"role":r,"processes_per_cell":n,"input":str(f),"stdout_sha256":o} for k,(f,r,n,o) in cases.items()},
   "contrasts":contrasts,"statistics":stats}
final=output/"results.json";final.write_text(json.dumps(h,indent=2)+"\n")
print("results",sha(final),"raw",h["raw_csv_sha256"],"rows",len(rows),flush=True)
for k,data in stats.items():
    print(k,{c:(round(v["wall_ms"]["median"],4),[round(x,4) for x in v["wall_ms"]["bootstrap90"]]) for c,v in data.items()},flush=True)
