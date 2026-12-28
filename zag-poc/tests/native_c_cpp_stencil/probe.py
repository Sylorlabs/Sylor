#!/usr/bin/env python3
"""Compare exact optimized GCC C and C++ source modes without timing."""
import argparse
import hashlib
import json
import os
import random
import re
import struct
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARCHIVE_SHA="13852f012b33e8cd6bc11dacc817ab4ef87fef6ec8dd7f61a802841ace467900"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok,why):
    if not ok: raise RuntimeError(why)


def model(raw,n,t):
    start=list(struct.unpack("<"+"H"*(n*n),raw))
    cur=[[start[y*n+x] if 0<x<n-1 and 0<y<n-1 else 0 for x in range(n)] for y in range(n)]
    for _ in range(t):
        nxt=[[0]*n for _ in range(n)]
        for y in range(1,n-1):
            for x in range(1,n-1):
                nxt[y][x]=(4*cur[y][x]+cur[y-1][x]+cur[y+1][x]+cur[y][x-1]+cur[y][x+1])//8
        cur=nxt
    return [v for row in cur for v in row]


def array(n,style,seed):
    rng=random.Random(seed)
    z=[]
    for y in range(n):
        for x in range(n):
            if style=="boot":
                val=(97*x+131*y+((31*x*y)^(19*x)))&65535
            elif style=="max":
                val=65535
            elif style=="east":
                val=512 if (x,y)==(11,8) else 0
            else:
                val=rng.randrange(65536)
            z.append(val)
    return struct.pack("<"+"H"*(n*n),*z)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args()
    archive,work=a.archive.resolve(),a.work.resolve()
    af=(archive/"verification.json").read_bytes()
    require(sha(af)==ARCHIVE_SHA,"wrong untimed archived fixture evidence")
    old=json.loads(af)
    work.mkdir()
    os.sched_setaffinity(0,{a.cpu})
    args=("-O3","-march=native","-flto")
    report={"test":"same full-grid source in optimized C17 and C++20",
      "scope":"static generated machine-code comparison and exact untimed correctness",
      "source_sha256":sha((HERE/"stencil.c").read_bytes()),"archive_verification_sha256":ARCHIVE_SHA,
      "cpu_model":next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),None),
      "cpu_affinity":a.cpu,"builds":{},"cases":{},"timed":False}
    execs={}
    for name,cc,dialect in (("C","gcc","c17"),("C++","g++","c++20")):
        target="stencil-"+dialect
        cmd=[cc,*args,"-std="+dialect,"-x","c" if name=="C" else "c++",str(HERE/"stencil.c"),"-o",target]
        subprocess.run(cmd,cwd=work,check=True,timeout=40,capture_output=True)
        exe=work/target
        execs[name]=exe
        subprocess.run(["objcopy","--dump-section",f".text={target}.text",target],cwd=work,check=True,timeout=10)
        assy=subprocess.check_output(["objdump","-d","-Mintel",target],cwd=work,text=True)
        (work/(target+".asm")).write_text(assy)
        text=(work/(target+".text")).read_bytes()
        function=assy.split("<main>:",1)[1].split("\n\n",1)[0]
        body=[line.split("\t")[-1].strip() for line in function.splitlines() if "\t" in line]
        # Extract individual machine instructions, not linker labels.
        ops={insn.split()[0] for insn in body if insn.split()}
        report["builds"][name]={"command":[cc,*args,"-std="+dialect,"-x","c" if name=="C" else "c++","stencil.c","-o",target],
             "compiler":subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
             "elf_sha256":sha(exe.read_bytes()),"text_sha256":sha(text),"text_bytes":len(text),
             "main_label_instructions_count":len(body),
             "explicit_vector_ops_in_main":sorted(ops & {"vpsrad","vpsrld","vpslld","vpaddd","vpsllq","vpsrlq","vmovdqu","vmovdqu64"}),
             "idiv_in_main":sum(insn.split()[0]=="idiv" for insn in body if insn.split())}
        require(re.search(r"\b(vpaddd|vpaddq)\b",function) and re.search(r"\bvpsra[dq]\b",function),
                "expected actual vector arithmetic in inlined update")
    report["text_byte_identical"]=(work/"stencil-c17.text").read_bytes()==(work/"stencil-c++20.text").read_bytes()
    report["elf_byte_identical"]=execs["C"].read_bytes()==execs["C++"].read_bytes()
    cases=[]
    for name in ("large-center","large-near-edge","weak-9","max-center","max-clipped","east-critical"):
        row=old["exact"][name];n,t,x,y=row["n"],row["t"],*row["query"]
        raw=array(n,row["style"],20261228 if name=="large-near-edge" else 0)
        require(sha(raw)==row["input_sha256"],(name,"fixture digest diverged"))
        cases.append((name,n,t,x,y,raw,False,row["output"]))
    for n in (3,4,5,9,15,16,17,31,32,33,48):
        for t in (0,1,2,9):
            x,y=(n//2,0) if (n+t)%5==0 else (n//2,n//2)
            cases.append((f"all-{n}-{t}",n,t,x,y,array(n,"random",(n<<8)|t),True,None))
    checks=0
    for label,n,t,x,y,raw,whole,expected in cases:
        full=model(raw,n,t)
        answer=full[y*n+x]
        require(expected is None or answer==expected,(label,"archived result differs"))
        mode="all" if whole else "one"
        want=("|".join(map(str,full)) if whole else str(answer)).encode()+b"\n"
        (work/"input.bin").write_bytes(raw)
        for name,exe in execs.items():
            r=subprocess.run([str(exe),str(n),str(t),"input.bin",str(x),str(y),mode],cwd=work,
                             capture_output=True,timeout=8)
            require((r.returncode,r.stdout,r.stderr)==(0,want,b""),(label,name,r,want[:120]))
            checks+=1
        report["cases"][label]={"same_archived_input_and_result":expected is not None,
            "mode":mode,"raw_sha256":sha(raw),"exact_stdout_sha256":sha(want)}
    (work/"input.bin").write_bytes(b"\0"*17)
    for name,exe in execs.items():
        for n,t,x,y in ((3,1,1,1),(513,1,1,1),(3,25,1,1),(3,2,-1,1)):
            r=subprocess.run([str(exe),str(n),str(t),"input.bin",str(x),str(y),"one"],cwd=work,
                             capture_output=True,timeout=8)
            require((r.returncode,r.stdout,r.stderr)==(2,b"",b""),(name,n,t,x,y,r))
            checks+=1
    report["exact_native_checks"]=checks
    report["exact_archived_inputs"]=6
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":main()
