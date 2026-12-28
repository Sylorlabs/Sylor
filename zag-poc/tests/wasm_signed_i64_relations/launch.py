#!/usr/bin/env python3
import argparse,hashlib,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description="Build exact patched focused Wasm emitter")
p.add_argument("root",type=Path);p.add_argument("work",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args();root,work=a.root.resolve(),a.work.resolve()
seed=root/"znc"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
out=work/"exact-wasm";assert not out.exists()
argv=["timeout","120","taskset","-c",str(a.cpu),str(seed),"selfhost/native/wasm_signed_compare_driver.syl",
      "--no-analyze","--no-zagd","--no-foreground-cache","-o",str(out)]
t=time.monotonic_ns()
q=subprocess.run(argv,cwd=work/"overlay",capture_output=True)
record={"returncode":q.returncode,"elapsed_ns":time.monotonic_ns()-t,"pinned_seed_sha256":sha(seed)}
if out.is_file():record.update(elf_sha256=sha(out),elf_bytes=out.stat().st_size)
(work/"build-provenance.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps(record),flush=True)
print(q.stdout.decode(),end="")
print(q.stderr.decode(),end="")
raise SystemExit(q.returncode)
