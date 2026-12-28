#!/usr/bin/env python3
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("pin",type=Path);p.add_argument("oracle",type=Path);p.add_argument("work",type=Path)
p.add_argument("machine",type=Path);p.add_argument("--cpu",type=int,default=2)
a=p.parse_args()
root,oracle,work=(x.resolve() for x in (a.pin,a.oracle,a.work))
sys.path.insert(0,str(oracle))
import verify as proof
os.sched_setaffinity(0,{a.cpu})
sha=lambda b:hashlib.sha256(b).hexdigest()
elf=work/"token-probe"; fixtures=work/"fixtures"
build=json.loads((work/"build-proof.json").read_text())
assert sha(elf.read_bytes())==build["elf_sha256"]
m=json.loads(a.machine.read_text())
flags=("00","10","01","11","20","21")
fail=[]
def run(flag,action,path):
    q=subprocess.run([elf,flag,action,path],capture_output=True,timeout=25)
    return q.returncode,q.stdout,q.stderr
def need(ok,label):
    if not ok:fail.append(label)
def outxyz(q):
    return {"exit":q[0],"stdout_sha256":sha(q[1]),"stderr_sha256":sha(q[2])}
enum_expect="".join(f"K|{i}|{v}\n" for i,name,v in m["ordinal_code_pairs"])+"PAIRS|2209|EOF|1\n"
enums={}
for flag in flags+("st",):
    result=run(flag,"enum",fixtures/"empty.syl")
    need(result==(0,enum_expect.encode(),b""),("enum",flag,outxyz(result)))
    enums[flag]=outxyz(result)
for name,raw in {
 "zero.syl":b"",
 "last.syl":b"fn last()i32{return 42;}",
 "comment.syl":b"fn last()i32{return 42;}\n// trailing comment",
 "interp.syl":'''fn sample(__zag_script_context:*opaque)[]u8 {
    return f"{{λ}} {next(1)} {nested("a'b")} {true} end";
}
'''.encode(),
 "format.syl":b"pub fn answer(n:i32)i32 { let q:i32 = n*2; if(q>0){return q;} return 0; }\n",
 "incomplete.syl":b"fn unfinished(",
 "bad-delimiter.syl":b"fn unfinished()i32 { return (1 + 2]; }\n",
 "bad-interp.syl":b'fn sample(__zag_script_context:*opaque)[]u8 { return f"empty {}"; }\n',
 "missing.syl":b'@import("unavailable.syl")\nfn entry()i32{return 0;}\n',
}.items():
    dest=fixtures/name
    if dest.exists():assert dest.read_bytes()==raw
    else:dest.write_bytes(raw)
targets={k:(root/v[0],v[2]) for k,v in proof.FROZEN.items()}
targets.update({k:(fixtures/path,shape) for k,path,shape in (
  ("qualified","qualified-root.syl",(5,2,2,0,37)),("empty","empty.syl",(0,1,0,0,0)),
  ("variant-extra","variant-extra.syl",(3,1,0,1,14)),("zero","zero.syl",(0,1,0,0,0)),
  ("last","last.syl",None),("comment","comment.syl",None),("interp","interp.syl",None))})
out={}
for name,(target,shape) in targets.items():
    base=run("00","trace",target)
    need(base[0]==0 and not base[2],("base-trace",name,outxyz(base)))
    if base[0]!=0 or base[2]:continue
    reports={}
    for flag in flags:
        q=base if flag=="00" else run(flag,"trace",target)
        need(q==base,("trace-pair",name,flag,outxyz(base),outxyz(q)))
        if q[0]!=0:continue
        try:
            valid=proof.parse_trace(q[1],target,[root,fixtures],shape)
            if name=="qualified":
                assert valid["clones"]==4 and valid["rewritten_root_spans"]==[["fld","id","left.n"],["fld","id","right.n"]]
            if name=="variant-extra":assert valid["resource_inputs_sha256"]=={str(fixtures/"variant-data.txt"):sha(b"native parser oracle asset\n")}
            if name=="interp":assert tuple(valid["counts"])==(1,1,0,0,10) and valid["exact_coordinates"]==9
            reports[flag]=valid
        except (AssertionError,ValueError) as err:
            fail.append(("independent-oracle",name,flag,repr(err)))
    if "00" not in reports:continue
    expected=reports["00"]["timed_stdout"].encode()
    for flag in flags+("st",):
        q=run(flag,"small",target)
        need(q==(0,expected,b""),("small",name,flag,outxyz(q)))
    out[name]={"path":str(target),"shape":shape,"trace_hashes":{flag:r["trace_sha256"] for flag,r in reports.items()},
               "baseline":reports["00"]}
invalid={}
for suffix,want in (("incomplete","E0001"),("bad-delimiter",None),("bad-interp","E0020"),("missing","cannot read")):
    target=fixtures/f"{suffix}.syl"; base=run("st","small",target); tr=run("00","trace",target)
    if suffix=="bad-delimiter":
        # Pinned parse_primary uses adv() after the grouped expression
        # without checking its delimiter kind. Record, do not fix here.
        need(base[0]==0 and base[1].startswith(b"UNIT|1|1|0|0|5|") and base[2]==b"",
            (suffix,"unexpected existing baseline permissiveness",base))
    else:
        need(base[0]==1 and (not want or want.encode() in base[1]+base[2]),(suffix,"unexpected baseline",base))
    for flag in flags:
        q=run(flag,"small",target);t=run(flag,"trace",target)
        need(q==base,(suffix,flag,"mode changed old diagnostics",outxyz(q),outxyz(base)))
        need(t==tr,(suffix,flag,"mode changed trace prefix",outxyz(t),outxyz(tr)))
    invalid[suffix]={"base":[base[0],base[1].decode(),base[2].decode()],"protected_modes":flags,"legacy_accepts_mismatched_grouping":suffix=="bad-delimiter"}
fmt={}
for suffix in ("format","interp","empty","last"):
    target=fixtures/f"{suffix}.syl"; stock=run("st","fmt",target)
    need(stock[0]==0 and not stock[2],("format base",suffix,stock))
    for flag in flags:
        q=run(flag,"fmt",target)
        need(q==stock,("format",suffix,flag,outxyz(q),outxyz(stock)))
    fmt[suffix]={"stdout_bytes":len(stock[1]),**outxyz(stock)}
total=sum(v["baseline"]["counts"][4] for v in out.values())
report={"elf_sha256":build["elf_sha256"],"flags":flags,"enum_checks_per_flag":2209,
        "enum":enums,"traces":out,"total_origins_per_flag":total,"invalid":invalid,"formatter":fmt,"failures":fail}
destination=work/"check-proof.json"
destination.write_text(json.dumps(report,indent=2,default=lambda b:b.decode(errors="backslashreplace"))+"\n")
print(json.dumps({"total_origins_per_flag":total,"passed_traces":list(out),
                  "formatter":fmt,"failures":fail,"sha256":sha(destination.read_bytes())},
                  indent=2,default=lambda b:b.decode(errors="backslashreplace")))
raise SystemExit(bool(fail))
