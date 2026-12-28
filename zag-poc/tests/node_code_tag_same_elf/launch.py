#!/usr/bin/env python3
import argparse,datetime,hashlib,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("work",type=Path);p.add_argument("seed",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args();work,seed=a.work.resolve(),a.seed.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
out=work/"node-toggle-driver";assert not out.exists()
argv=["timeout","480","taskset","-c",str(a.cpu),str(seed),"selfhost/native/research_node_tag.syl",
      "-o",str(out),"--no-zagd","--no-analyze","--no-foreground-cache"]
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
t0=time.monotonic_ns()
with (work/"build.log").open("wb") as f:q=subprocess.run(argv,cwd=work/"overlay",stdout=f,stderr=subprocess.STDOUT)
r={"returncode":q.returncode,"start":start,"end":datetime.datetime.now(datetime.timezone.utc).isoformat(),
   "elapsed_ns":time.monotonic_ns()-t0}
if out.is_file():r.update(elf_sha256=sha(out),elf_bytes=out.stat().st_size)
(work/"build-provenance.json").write_text(json.dumps(r,indent=2)+"\n")
print(json.dumps(r),flush=True)
print((work/"build.log").read_text(),flush=True)
raise SystemExit(q.returncode)
