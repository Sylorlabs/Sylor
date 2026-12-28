#!/usr/bin/env python3
import argparse,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("root","work","fixtures","out"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=6)
a=p.parse_args()
root,work,fx,out=(getattr(a,k).resolve() for k in ("root","work","fixtures","out"))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seed=root/"znc";patch=work/"exact-wasm"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert sha(patch)==json.loads((work/"build-provenance.json").read_text())["elf_sha256"]
os.sched_setaffinity(0,{a.cpu})
out.mkdir(parents=True)
spec=json.loads((fx/"spec.json").read_text())
names=[*spec["ops"],spec["effect"],spec["typed_local"],*spec["passing_holdouts"],*spec["scope_holdouts"]]
report={}
for k in names:
    source=fx/(k+".syl")
    rs={"wasm_source_sha256":sha(source)}
    stock=out/(k+".stock.wasm")
    exact=out/(k+".exact.wasm")
    mode={
      "strict_stock_wasm":([seed,source,"--strict","--target","wasm","--no-zagd","--no-foreground-cache","-o",stock],stock),
      "patched_actual_emit_wasm_dir":([patch,source,exact],exact),
    }
    ns=fx/(k+".native.syl")
    if ns.is_file():
        exe=out/(k+".native")
        rs["native_source_sha256"]=sha(ns)
        mode["strict_native_x86"]=([seed,ns,"--strict","--no-zagd","--no-foreground-cache","-o",exe],exe)
    for label,(argv,artifact) in mode.items():
        q=subprocess.run(argv,cwd=root,capture_output=True,timeout=40)
        assert q.returncode==0 and artifact.is_file(),(k,label,q.returncode,q.stdout,q.stderr)
        rs[label]={"sha256":sha(artifact),"bytes":artifact.stat().st_size}
    report[k]=rs
    print(k,"emitted",flush=True)
(out/"artifacts.json").write_text(json.dumps(report,indent=2)+"\n")
