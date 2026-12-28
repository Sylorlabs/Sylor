#!/usr/bin/env python3
"""Build one strict ordinary Sylor program and one optimized GCC C++ control."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("pin",type=Path);p.add_argument("work",type=Path);p.add_argument("--cpu",type=int,default=2)
a=p.parse_args(); root,out=(x.resolve() for x in (a.pin,a.work))
cwd=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
head="b287e04fe118595f577f877fae29f70bb87a8133"
assert git("rev-parse","HEAD")==head and not git("status","--porcelain","--untracked-files=no")
assert not out.exists() and not out.is_relative_to(Path(git("rev-parse","--show-toplevel")))
seed=root/"znc"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
out.mkdir(parents=True)
os.sched_setaffinity(0,{a.cpu})
(out/"std").symlink_to(root/"std",target_is_directory=True)
shutil.copy2(root/"sylor.mod",out/"sylor.mod")
(out/"tests").mkdir()
body=(cwd/"stencil_body.syl").read_text()
src=(cwd/"driver.syl").read_text()
assert body.count("@MODE@")==1 and body.count("@EAST@")==1 and src.count("@UPDATE_BODIES@")==1
entry=out/"tests/stencil_select.syl"
entry.write_text(src.replace("@UPDATE_BODIES@",body.replace("@MODE@","good").replace("@EAST@","(src[i+1] as i32)")+
    body.replace("@MODE@","wrong").replace("@EAST@","0")))
gxx=shutil.which("g++")
cmd_syl=["timeout","90",str(seed),"tests/stencil_select.syl","--strict","--no-cache","--no-zagd","--no-analyze",
         "-o",str(out/"sylor-stencil")]
cmd_cpp=[gxx,"-O3","-march=native","-flto","-std=c++20",str(cwd/"stencil.cc"),"-o",str(out/"gcc-stencil")]
v={"head":head,"seed_sha256":sha(seed),"generated_sylor_source_sha256":sha(entry),
   "gcc_version":subprocess.check_output([gxx,"--version"],text=True).splitlines()[0],
   "cpp_source_sha256":sha(cwd/"stencil.cc")}
for label,cmd in (("sylor",cmd_syl),("gcc",cmd_cpp)):
    p=subprocess.run(cmd,cwd=out,capture_output=True)
    v[label]={"argv":cmd,"exit":p.returncode,"stdout":p.stdout.decode(),"stderr":p.stderr.decode()}
    if (out/f"{label}-stencil").is_file():v[label]["sha256"]=sha(out/f"{label}-stencil")
    (out/"build.json").write_text(json.dumps(v,indent=2)+"\n")
    print(json.dumps(v[label]),flush=True)
    if p.returncode!=0:raise SystemExit(p.returncode)
