#!/usr/bin/env python3
"""One paired setup-inclusive native campaign, only after exact parity."""
import argparse,csv,hashlib,json,os,random,resource,shutil,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("work",type=Path);p.add_argument("verified",type=Path);p.add_argument("out",type=Path)
p.add_argument("--cpu",type=int,default=7)
p.add_argument("--from-captured",type=Path,help="Summarize a complete original raw CSV, never measure again.")
args=p.parse_args()
work,valid,out=(k.resolve() for k in (args.work,args.verified,args.out))
os.sched_setaffinity(0,{args.cpu})
j=json.loads((valid/"verification.json").read_text())
assert j["program_runs"]==326 and j["wrong_east_mutant"]=={"expected_correct":1,"wrong_sylor":0,"wrong_gcc":0}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bins={role:work/f"{role}-stencil" for role in ("sylor","gcc")}
assert all(sha(exe)==j["images"][role] for role,exe in bins.items())
out.mkdir()
cases=("large-center","large-near-edge")
labels={"Sylor-base":("sylor","base"),"Sylor-cone":("sylor","cone"),
        "GCC-word-base":("gcc","base"),"GCC-word-cone":("gcc","cone"),
        "GCC-packed-base":("gcc","base16"),"GCC-packed-cone":("gcc","cone16")}
rng=random.Random(20262855)
opaque=list("ABCDEF");names=list(labels);rng.shuffle(names);rolemap=dict(zip(opaque,names))
seed_order=(0,1,5,2,4,3)
latin=[[opaque[(i+block)%6] for i in seed_order] for block in range(6)]
def run(label,n,t,f,x,y,want):
    role,mode=labels[label]
    start=time.monotonic_ns();before=resource.getrusage(resource.RUSAGE_CHILDREN)
    q=subprocess.run([bins[role],mode,str(n),str(t),f,str(x),str(y),"one"],capture_output=True,timeout=10)
    stop=time.monotonic_ns();after=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert q.returncode==0 and not q.stderr and q.stdout==f"{want}\n".encode(),(label,q,want)
    return stop-start,round((after.ru_utime-before.ru_utime)*1e9),round((after.ru_stime-before.ru_stime)*1e9)
rows=[]
if args.from_captured:
    shutil.copy2(args.from_captured,out/"paired.csv")
    with (out/"paired.csv").open(newline="") as f:
        for q in csv.DictReader(f):
            rows.append((q["case"],int(q["block"]),int(q["position"]),q["opaque_slot"],
                         int(q["wall_ns"]),int(q["user_ns"]),int(q["system_ns"])))
    for key in cases:
        for b in range(12):
            group=[r for r in rows if r[:2]==(key,b)]
            assert sorted(r[2] for r in group)==list(range(6))
            assert sorted(r[3] for r in group)==opaque
    assert len(rows)==144 and all(r[4]>0 and r[5]>=0 and r[6]>=0 for r in rows)
    for key in cases:
        assert sha(valid/(key+".raw"))==j["exact"][key]["input_sha256"]
else:
    with (out/"paired.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(("case","block","position","opaque_slot","wall_ns","user_ns","system_ns"))
        for key in cases:
            f=valid/(key+".raw"); d=j["exact"][key]; n,t=d["n"],d["t"];x,y=d["query"];want=d["output"]
            assert sha(f)==d["input_sha256"]
            for label in names:run(label,n,t,f,x,y,want)
            orders=latin+latin;rng.shuffle(orders)
            for block,order in enumerate(orders):
                for position,slot in enumerate(order):
                    row=(key,block,position,slot,*run(rolemap[slot],n,t,f,x,y,want))
                    rows.append(row);w.writerow(row)
            assert sha(f)==d["input_sha256"]
assert all(sha(exe)==j["images"][role] for role,exe in bins.items())
questions={
    "Sylor-cone_over_Sylor-base":("Sylor-cone","Sylor-base"),
    "GCC-word-cone_over_GCC-word-base":("GCC-word-cone","GCC-word-base"),
    "GCC-packed-cone_over_GCC-packed-base":("GCC-packed-cone","GCC-packed-base"),
    "Sylor-base_over_GCC-word-base":("Sylor-base","GCC-word-base"),
    "Sylor-cone_over_GCC-word-cone":("Sylor-cone","GCC-word-cone"),
    "Sylor-base_over_GCC-packed-base":("Sylor-base","GCC-packed-base"),
    "Sylor-cone_over_GCC-packed-cone":("Sylor-cone","GCC-packed-cone"),
}
def summary(values,seed):
    r=random.Random(seed); b=sorted(statistics.median(r.choices(values,k=len(values))) for _ in range(3000))
    return {"median":statistics.median(values),"bootstrap90":[b[150],b[2849]],"pairs":len(values)}
stats={}
for k,key in enumerate(cases):
    c={i:{rolemap[r[3]]:r for r in rows if r[:2]==(key,i)} for i in range(12)}
    medians={name:[statistics.median(block[name][i] for block in c.values())/1e6 for i in (4,5,6)] for name in names}
    per={}
    for d,(label,(a,b)) in enumerate(questions.items()):
        entry={}
        for field,index in (("wall",4),("user",5),("system",6)):
            before=[g[b][index] for g in c.values()];after=[g[a][index] for g in c.values()]
            diffs=[(x-y)/1e6 for x,y in zip(after,before)]
            result={"paired_delta_ms":summary(diffs,k*100+d*10+index),"faster":sum(x<0 for x in diffs)}
            if min(before)>0:
                result["paired_ratio"]=summary([x/y for x,y in zip(after,before)],k*100+d*10+index+1)
            entry[field]=result
        per[label]=entry
    stats[key]={"mode_median_wall_user_system_ms":medians,"paired_comparisons":per,
                "work_counts":j["exact"][key]["source_region_counts"]}
g=out/"results.json"
g.write_text(json.dumps({"images":j["images"],"verification_sha256":sha(valid/"verification.json"),
    "cpu":args.cpu,"cpu_model":next(x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),
    "opaque_order_key":rolemap,"num_checked_processes":len(rows),"summary_from_original_captured_csv":bool(args.from_captured),"raw_csv_sha256":sha(out/"paired.csv"),
    "scope":"fresh process, input file read, setup/decode/boundaries/two allocations, all T steps, observation and release; no timed counters",
    "stats":stats},indent=2)+"\n")
print("results",sha(g),"raw",sha(out/"paired.csv"),"rows",len(rows))
for k,e in stats.items():
    print(k,e["mode_median_wall_user_system_ms"])
    print({q:v["wall"]["paired_ratio"] for q,v in e["paired_comparisons"].items()})
