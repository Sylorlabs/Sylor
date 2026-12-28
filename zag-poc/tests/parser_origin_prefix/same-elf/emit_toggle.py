#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,os,subprocess,time
p=argparse.ArgumentParser()
for k in ("root","driver","work"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args()
root,driver,work=(getattr(a,k).resolve() for k in ("root","driver","work"))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(driver)=="ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca"
os.sched_setaffinity(0,{a.cpu})
report={}
for mode in ("timed","trace"):
    src=work/mode/"selfhost/research_parser_frontend.syl"
    dst=work/(mode+".elf");assert not dst.exists()
    t=time.monotonic_ns()
    q=subprocess.run([driver,src,dst],cwd=root,capture_output=True,timeout=85)
    row={"elapsed_ns":time.monotonic_ns()-t,"returncode":q.returncode,
         "route":q.stdout.decode().strip().replace("\n","/"),"diagnostics":q.stderr.decode()}
    if dst.is_file():row.update(bytes=dst.stat().st_size,elf_sha256=sha(dst))
    report[mode]=row
    (work/"emission.json").write_text(json.dumps(report,indent=2)+"\n")
    print(mode,row,flush=True)
    assert q.returncode==0 and dst.is_file() and q.stderr==b"" and q.stdout.startswith(b"verified-ast-bridge")
