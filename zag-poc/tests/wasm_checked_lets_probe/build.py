#!/usr/bin/env python3
"""Build the isolated checked-scalar harness from pristine pinned Sylor."""
import argparse,hashlib,json,shutil,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("root",type=Path);p.add_argument("work",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args();root,work=a.root.resolve(),a.work.resolve()
h=Path(__file__).resolve().parent
git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert git("rev-parse","HEAD")=="b287e04fe118595f577f877fae29f70bb87a8133"
assert not git("status","--porcelain","--untracked-files=no")
assert not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel")))
seed=root/"znc"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
overlay=work/"overlay";overlay.mkdir(parents=True)
for d in ("selfhost","std"):
    shutil.copytree(root/d,overlay/d,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready","*.elf","*.out"))
shutil.copy2(root/"sylor.mod",overlay)
src=overlay/"selfhost/native/research_checked_scalar_wasm.syl"
shutil.copy2(h/"driver.syl",src)
out=work/"checked-scalar-wasm"
argv=["timeout","240","taskset","-c",str(a.cpu),str(seed),"selfhost/native/research_checked_scalar_wasm.syl",
      "--no-analyze","--no-zagd","--no-foreground-cache","-o",str(out)]
pins={k:sha(root/k) for k in ("selfhost/zir.syl","selfhost/zir_contract.syl","selfhost/typed.syl","selfhost/native/wasm.syl")}
info={"head":git("rev-parse","HEAD"),"seed_sha256":sha(seed),"sources":pins,
      "driver_source_sha256":sha(src)}
(work/"source-pins.json").write_text(json.dumps(info,indent=2)+"\n")
print(json.dumps(info),flush=True)
t=time.monotonic_ns()
q=subprocess.run(argv,cwd=overlay,capture_output=True)
record={"returncode":q.returncode,"elapsed_ns":time.monotonic_ns()-t}
if out.is_file():record.update(elf_sha256=sha(out),elf_bytes=out.stat().st_size)
(work/"build-provenance.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps(record),flush=True)
print(q.stdout.decode(),end="");print(q.stderr.decode(),end="")
raise SystemExit(q.returncode)
