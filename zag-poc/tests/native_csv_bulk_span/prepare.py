#!/usr/bin/env python3
"""Generate the exact pinned private fusion fixture plus a bulk-copy arm."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

HEAD="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
PROBE="ed98c62696a9b42869a3e83c6b25769c12709c1985d6b4f909f95f54c2d31c0e"
PINS={
 "std/csv.syl":"f85b6e7e0ef1da69acb34a6e252f7dc9932015198082718c6c48b5d5c51c1e0f",
 "std/list.syl":"002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608",
 "std/rt.syl":"c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec",
 "sylor.mod":"fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9"}
HERE=Path(__file__).resolve().parent
FLAGS=["tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","csv-bulk"]
def sha(data):return sha256(data).hexdigest()
def require(ok,value):
    if not ok:raise RuntimeError(value)
def replace(s,a,b):
    require(s.count(a)==1,("missing/ambiguous anchor",a))
    return s.replace(a,b)
def derive(source):
    require(sha(source)==PROBE,"wrong verified fusion fixture")
    txt=source.decode("utf8")
    txt=replace(txt,"rows:i32, cells:i32, in_row:i32, parse_ok:i32 }",
         "rows:i32, cells:i32, in_row:i32, parse_ok:i32, bulk:i32, track:i32,\n"
         "                    copies:i32, copied:i32, grows:i32, fallbacks:i32 }")
    where="fn q_byte(s:*FusionSink,b:u8)void {"
    txt=replace(txt,where,(HERE/"bulk.syl").read_text()+"\n"+where)
    txt=replace(txt,"    q_piece(s,input,a,b);\n}",
         "    if(s.*.bulk!=0){q_piece_bulk(s,input,a,b);}\n    else {q_piece(s,input,a,b);}\n}")
    where="fn main()i32 {\n    if(_zag_argc()!=9){return 2;}"
    txt=replace(txt,where,(HERE/"guards.syl").read_text()+"\n"+where+
                "\n    if(@strEq(_zag_arg(8),\"guards\")){return q_guard_cases();}")
    txt=replace(txt,"        let s:FusionSink=FusionSink{.out=make[u8](64)",
         "        let bulk:i32=(@strEq(mode,\"bulk\")||@strEq(mode,\"bulk-count\")) as i32;\n"
         "        let track:i32=@strEq(mode,\"bulk-count\") as i32;\n"
         "        let s:FusionSink=FusionSink{.out=make[u8](64)")
    txt=replace(txt,".rows=0,.cells=0,.in_row=0,.parse_ok=1};",
         ".rows=0,.cells=0,.in_row=0,.parse_ok=1,.bulk=bulk,.track=track,"
         ".copies=0,.copied=0,.grows=0,.fallbacks=0};")
    txt=replace(txt,'        if(@strEq(mode,"count")){number(s.cells);number(s.limited);number(s.out.len);}',
         '        if(@strEq(mode,"count")||track!=0){number(s.cells);number(s.limited);number(s.out.len);}\n'
         '        if(track!=0){number(s.copies);number(s.copied);number(s.grows);number(s.fallbacks);number(s.out.cap);}')
    return txt.encode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("probe",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=8)
    a=p.parse_args();repo,work=a.repo.resolve(),a.work.resolve()
    git=lambda *v:subprocess.check_output(["git","-C",repo,*v],text=True).strip()
    require(git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=no"),"not clean pin")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"new external work required")
    seed=repo/"znc";require(sha(seed.read_bytes())==SEED,"wrong seed")
    mods={k:(repo/k).read_bytes() for k in PINS}
    require({k:sha(v) for k,v in mods.items()}==PINS,"wrong module bytes")
    native=derive(a.probe.resolve().read_bytes())
    (work/"tests").mkdir(parents=True);(work/"std").mkdir()
    for k,v in mods.items():(work/k).write_bytes(v)
    (work/"tests/probe.syl").write_bytes(native)
    os.sched_setaffinity(0,{a.cpu})
    r=subprocess.run([str(seed),*FLAGS],cwd=work,timeout=45)
    if r.returncode != 0:raise SystemExit(r.returncode)
    artifact={"pin":HEAD,"seed_sha256":SEED,"module_sha256":PINS,"old_probe_sha256":PROBE,
              "generated_sha256":sha(native),"elf_sha256":sha((work/"csv-bulk").read_bytes()),"flags":FLAGS}
    (work/"build.json").write_text(json.dumps(artifact,sort_keys=True,indent=2)+"\n")
    print(json.dumps(artifact,sort_keys=True))
if __name__=="__main__":main()
