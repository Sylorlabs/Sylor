#!/usr/bin/env python3
import argparse,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("root","work","fixtures","prior","out"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=6)
a=p.parse_args()
root,work,fixtures,prior,out=(getattr(a,k).resolve() for k in ("root","work","fixtures","prior","out"))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
spec=json.loads((fixtures/"cases.json").read_text())
seed=root/"znc";driver=work/"checked-scalar-wasm"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert sha(driver)==json.loads((work/"build-provenance.json").read_text())["elf_sha256"]
assert sha(prior)=="0fa29f76339389c687be5d865d0e2d452b2119ae6388ee9f5b453552a9c0b5ba"
out.mkdir();os.sched_setaffinity(0,{a.cpu})
def run(args):
    return subprocess.run(args,cwd=root,capture_output=True,timeout=55)
r={"positive":{},"refused_sources":{},"refused_ssa_mutants":{}}
for k,(_,__,___,ct) in spec["positive"].items():
    f=fixtures/(k+".syl")
    w=out/(k+".wasm"); wr=out/(k+".report.wasm")
    p0=run([driver,f,w]);p1=run([driver,f,wr,"report"])
    assert (p0.returncode,p0.stdout,p0.stderr)==(0,b"",b""),(k,p0)
    counts=("WZ_LETS|"+"|".join(map(str,ct))+"\n").encode()
    assert (p1.returncode,p1.stdout,p1.stderr)==(0,b"",counts),(k,p1,counts)
    assert w.read_bytes()==wr.read_bytes(),k
    n=out/(k+".native");p2=run([seed,fixtures/(k+".native.syl"),"--strict",
        "--no-zagd","--no-foreground-cache","-o",n])
    assert p2.returncode==0 and n.is_file(),(k,p2)
    r["positive"][k]={"source":sha(f),"wasm":sha(w),"native":sha(n),
        "witness_let_alias_ops":ct,"report_exact_bytes":True}
    print(k, r["positive"][k],flush=True)
for k,reason in spec["source_refusals"].items():
    f=fixtures/(k+".syl");w=out/(k+".refused.wasm")
    x=run([driver,f,w])
    assert x.returncode>0 and not w.exists(),(k,x)
    s=x.stderr.decode().strip().split("\n")[-1]
    if reason is not None:assert reason in s,(k,reason,s,x.stdout)
    r["refused_sources"][k]={"exit":x.returncode,"reason":s}
    print(k,r["refused_sources"][k],flush=True)
for k,reason in spec["ssa_mutants"].items():
    w=out/(k+".mutant.wasm")
    x=run([driver,fixtures/"alias-chain-i64.syl",w,k])
    assert x.returncode>0 and not w.exists() and reason.encode() in x.stderr,(k,x,reason)
    r["refused_ssa_mutants"][k]={"exit":x.returncode,"reason":x.stderr.decode().strip()}
    print(k,r["refused_ssa_mutants"][k],flush=True)
for key,other in (("alias-chain-i64","inline-i64"),("alias-bound-i64","inline-i64"),("alias-only-i64","identity-i64")):
    assert (out/(key+".wasm")).read_bytes()==(out/(other+".wasm")).read_bytes(),(key,other)
existing=out/"prior.refused.wasm"
p=run([prior,fixtures/"alias-chain-i64.syl",existing])
assert p.returncode>0 and not existing.exists(),p
r["predecessor_refuses_let_input"]={"exit":p.returncode,"reason":p.stderr.decode().strip()}
for k in ("inline-i64","identity-i64"):
    w=out/(k+".prior.wasm")
    p=run([prior,fixtures/(k+".syl"),w])
    assert p.returncode==0 and w.read_bytes()==(out/(k+".wasm")).read_bytes(),(k,p)
r["artifact_equivalences"]=["alias-chain-i64 == alias-bound-i64 == inline-i64 == predecessor inline",
    "alias-only-i64 == identity-i64 == predecessor identity"]
(out/"compile-proof.json").write_text(json.dumps(r,indent=2)+"\n")
