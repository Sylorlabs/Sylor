#!/usr/bin/env python3
"""Emit parser frontends from the existing pristine focused source driver."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("root","driver","work"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args()
root,driver,work=(getattr(a,k).resolve() for k in ("root","driver","work"))
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(driver.read_bytes())=="ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca"
os.sched_setaffinity(0,{a.cpu})
emit=work/"emitted";emit.mkdir()
seq={f"prefix-{m}":work/"candidate"/m/"selfhost/research_parser_frontend.syl" for m in ("timed","trace")}
seq.update({f"{x}-formatter":work/"controls"/f"{x}-formatter.syl" for x in ("base","prefix")})
log=[]
for k,src in seq.items():
    dst=emit/(k+".elf");t=time.monotonic_ns()
    q=subprocess.run([driver,src,dst],cwd=root,capture_output=True,timeout=100)
    row={"case":k,"returncode":q.returncode,"elapsed_ns":time.monotonic_ns()-t,
         "route":q.stdout.decode().strip().replace("\n","/"),"diagnostics":q.stderr.decode()}
    if dst.is_file():row.update(bytes=dst.stat().st_size,elf_sha256=sha(dst.read_bytes()))
    log.append(row)
    (emit/"compile.json").write_text(json.dumps(log,indent=2)+"\n")
    print(row,flush=True)
    assert q.returncode==0 and dst.is_file() and q.stderr==b"" and q.stdout.startswith(b"verified-ast-bridge")
ref=None
for k in ("base","prefix"):
    ex=emit/(k+"-formatter.elf")
    q=subprocess.run([ex],cwd=root,capture_output=True,timeout=25)
    assert q.returncode==42 and q.stderr==b"", (k,q.returncode,q.stdout[:200],q.stderr[:200])
    assert b"fn answer()" in q.stdout and q.stdout.count(b"E|")>0,(k,q.stdout[:500])
    if ref is None:ref=q.stdout
    else:assert ref==q.stdout
    (emit/(k+"-formatter.stdout")).write_bytes(q.stdout)
print("formatter constructor proved same trace/events and idempotent text",sha(ref),flush=True)
