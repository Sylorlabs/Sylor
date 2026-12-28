#!/usr/bin/env python3
import argparse,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("root","work","fixtures","out"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=6)
a=p.parse_args()
root,work,fixtures,out=(getattr(a,k).resolve() for k in ("root","work","fixtures","out"))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s=fixtures/"cases.json";cases=json.loads(s.read_text())
seed=root/"znc";exact=work/"checked-scalar-wasm"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert sha(exact)==json.loads((work/"build-provenance.json").read_text())["elf_sha256"]
os.sched_setaffinity(0,{a.cpu})
out.mkdir()
def build(args,artifact):
    q=subprocess.run(args,cwd=root,capture_output=True,timeout=60)
    assert q.returncode==0 and artifact.is_file(),(args[1],q.returncode,q.stdout,q.stderr)
    return sha(artifact)
record={"positives":{},"refused_sources":{},"refused_candidate_mutants":{}}
for name in cases["positive"]:
    src=fixtures/(name+".syl")
    artifact=out/(name+".wasm")
    baseline=out/(name+".stock.wasm")
    native=out/(name+".native")
    proof={"source_sha256":sha(src)}
    proof["checked_wasm_sha256"]=build([exact,src,artifact],artifact)
    if name=="wrapped-i64":
        proof["ordinary_stock_wasm_sha256"]=build([seed,src,"--strict","--target","wasm","--no-zagd","--no-foreground-cache","-o",baseline],baseline)
    proof["strict_native_sha256"]=build([seed,fixtures/(name+".native.syl"),
        "--strict","--no-zagd","--no-foreground-cache","-o",native],native)
    record["positives"][name]=proof
    print(name,"accepted",proof["checked_wasm_sha256"],flush=True)
for name in cases["source_refusals"]:
    src=fixtures/(name+".syl");artifact=out/(name.replace("/","-")+".refused.wasm")
    q=subprocess.run([exact,src,artifact],cwd=root,capture_output=True,timeout=45)
    assert q.returncode>0 and not artifact.exists(),(name,q.returncode,q.stdout,q.stderr)
    record["refused_sources"][name]={"exit":q.returncode,"source_sha256":sha(src),"gate":q.stderr.decode().strip().split("\n")[-1]}
    print(name,"refused",record["refused_sources"][name],flush=True)
for name in cases["candidate_corruptions"]:
    artifact=out/(name+".mutant.wasm")
    q=subprocess.run([exact,fixtures/"wrapped-i64.syl",artifact,name],cwd=root,capture_output=True,timeout=45)
    assert q.returncode>=40 and not artifact.exists(),(name,q.returncode,q.stdout,q.stderr)
    record["refused_candidate_mutants"][name]={"exit":q.returncode,"gate":q.stderr.decode().strip().split("\n")[-1]}
    print(name,"refused",record["refused_candidate_mutants"][name],flush=True)
# A refusal may neither create nor overwrite an artifact.
existing=out/"do-not-overwrite.wasm";existing.write_bytes(b"sentinel")
z=subprocess.run([exact,fixtures/"wrapped-i64.syl",existing],cwd=root,capture_output=True,timeout=45)
assert z.returncode==3 and existing.read_bytes()==b"sentinel"
existing.unlink()
record["existing_output_preserved"]=True
(out/"compile-proof.json").write_text(json.dumps(record,indent=2)+"\n")
