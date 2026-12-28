#!/usr/bin/env python3
"""Verify retained native machine/IR witnesses from the exact control binaries."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("sylor",type=Path);p.add_argument("cpp",type=Path);p.add_argument("cpp_dump",type=Path)
a=p.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(a.sylor)=="b8a7625feed392c3f6a11e22a95682d640724d15d13be263e3514a5f37e0afda"
assert sha(a.cpp)=="c9231490b44236fdc3f97e6914655646d0764446ecb750c9122c02ed7d589da7"
def do(exe,opt,start,stop):
    h=subprocess.check_output(["objdump",*opt,"-mi386:x86-64","-M","intel","--no-show-raw-insn",
        f"--start-address={start:#x}",f"--stop-address={stop:#x}",str(exe)],text=True)
    return {int(m[1],16):" ".join(m[2].split()) for m in re.finditer(
      r"^\s*([a-f0-9]+):\s*([^\r\n]+)",h,re.M)}
def assertops(m,checks):
    assert all(m.get(i)==s for i,s in checks),(checks,m)
native=["-D","-b","binary","--adjust-vma=0x400000"]
callers=do(a.sylor,native,0x4045c3,0x4053e4)
assertops(callers,[(0x40466b,"call 0x4011a8"),(0x40485b,"call 0x402372"),
    (0x4050ae,"call 0x4045c3"),(0x4052ad,"call 0x403122")])
full=do(a.sylor,native,0x4020dd,0x4021bb)
assertops(full,[(0x4020dd,"mov rdx,0x28"),(0x4020fe,"mov QWORD PTR [rcx+0x0],rax"),
    (0x40210c,"mov QWORD PTR [rcx+0x8],rax"),(0x402134,"add rax,0x10"),
    (0x40214e,"mov QWORD PTR [rcx+0x0],rax"),(0x40215c,"mov QWORD PTR [rcx+0x8],rax"),
    (0x402187,"add rax,0x20"),(0x4021b4,"mov QWORD PTR [rcx+0x0],rax")])
sparse=do(a.sylor,native,0x404282,0x40439f)
assertops(sparse,[(0x404282,"mov rdx,0x10"),(0x4042a3,"mov QWORD PTR [rcx+0x0],rax"),
    (0x4042b1,"mov QWORD PTR [rcx+0x8],rax"),(0x40433b,"call 0x4057b4")])
assert not any(s=="call 0x402372" for s in do(a.sylor,native,0x403122,0x4045c3).values())
c=do(a.cpp,["-d","-C"],0x10e0,0x17d1)
assert c[0x11a7].startswith("call 17b0 <Result read_config<true>")
assert c[0x1209].startswith("call 1420 <Result read_config<false>")
assertops(c,[(0x1431,"sub rsp,0x1448"),(0x17c0,"sub rsp,0x868")])
txt=a.cpp_dump.read_text()
names=list(re.finditer(r"^;; Function read_config.*_Z11read_configILb([01])EE",txt,re.M))
assert [x[1] for x in names]==["0","1"]
hi=txt.find("\n;; Function ",names[1].end())
base=txt[names[0].start():names[1].start()]
sel=txt[names[1].start():hi if hi!=-1 else len(txt)]
meta=[l.strip() for l in base.splitlines() if re.search(r"entries\[[^]]*\]\.(value\.(ptr|len)|line)\s*=",l)]
assert len(meta)==3 and not re.search(r"entries\[[^]]*\]\.(value\.|line)",sel)
reads=[l.strip() for l in base.splitlines() if re.search(r"= entries\[[^]]*\]\.value\.",l)]
only=[l.strip() for l in sel.splitlines() if re.search(r"entries\[[^]]*\]\s*=\s*key;",l)]
assert len(reads)==2 and len(only)==1
r={"scope":"static native machine/optimized-IR evidence; not runtime timing/counters",
   "sylor_elf_sha256":sha(a.sylor),"gcc_elf_sha256":sha(a.cpp),
   "sylor_stock_parse_and_find_calls":{"0x40466b":callers[0x40466b],"0x40485b":callers[0x40485b]},
   "sylor_selected_call":{"0x4052ad":callers[0x4052ad]},
   "sylor_stock_commit":{hex(i):full[i] for i in (0x4020dd,0x4020fe,0x40210c,0x402134,0x40214e,0x40215c,0x402187,0x4021b4)},
   "sylor_selected_commit":{hex(i):sparse[i] for i in (0x404282,0x4042a3,0x4042b1,0x40433b)},
   "gcc_driver_routes":{hex(i):c[i] for i in (0x11a7,0x1209)},
   "gcc_fixed_stack_reservation_bytes":[0x1448,0x868],
   "gcc_stock_post_lto_metadata_stores":meta,"gcc_stock_post_lto_query_metadata_reads":reads,
   "gcc_selected_post_lto_key_store":only}
print(json.dumps(r,indent=2))
