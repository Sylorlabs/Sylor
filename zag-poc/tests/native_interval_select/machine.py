#!/usr/bin/env python3
"""Audit exact stock helper by binding the native view stream to mapped ELF bytes."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from prove import require,sha


def main(work):
    work=Path(work).resolve()
    image=(work/"stock").read_bytes()
    v=(work/"native.view").read_bytes()
    mode=re.search(rb"^// native-target=.*$",v,re.M)
    codehex=re.search(rb"^// machine-code-hex=([0-9a-f]+)$",v,re.M)
    require(mode and codehex and b"lowering=verified-ast-bridge" in mode[0],"wrong stock route")
    code=bytes.fromhex(codehex[1].decode())
    require(image[:6]==b"\x7fELF\x02\x01","wrong ELF")
    entry,phoff=struct.unpack_from("<QQ",image,24)
    entsize,n=struct.unpack_from("<HH",image,54)
    require(entsize==56,"wrong program header size")
    eligible=[]
    for i in range(n):
        typ,flags,offset,vaddr,_,filesz,_,_=struct.unpack_from("<IIQQQQQQ",image,phoff+i*entsize)
        if typ==1 and flags&1 and vaddr<=entry and entry+len(code)<=vaddr+filesz:
            eligible.append((offset,vaddr))
    require(len(eligible)==1,"ambiguous machine mapping")
    offset,vaddr=eligible[0]; start=offset+entry-vaddr
    require(image[start:start+len(code)]==code,"view bytes do not match stock artifact")
    # Exact pinned entry stub: save SP, direct call main, move retval, exit
    # syscall. The first function (label 1) follows; label 2 is main.
    require(code[:4]==bytes.fromhex("4989e7e8") and code[8:20]==bytes.fromhex("4889c748c7c03c0000000f05"),
            "unexpected stock entry prefix")
    clip_pos=20;main_pos=8+struct.unpack_from("<i",code,4)[0]
    require(clip_pos<main_pos<len(code),"malformed clip bounds")
    asm=subprocess.check_output(["objdump","-D","-b","binary","-m","i386:x86-64","-Mintel",
                                f"--adjust-vma={vaddr-offset:#x}",f"--start-address={entry+clip_pos:#x}",
                                f"--stop-address={entry+main_pos:#x}",str(work/"stock")],text=True)
    asm_main=subprocess.check_output(["objdump","-D","-b","binary","-m","i386:x86-64","-Mintel",
                                f"--adjust-vma={vaddr-offset:#x}",f"--start-address={entry+main_pos:#x}",
                                f"--stop-address={entry+len(code):#x}",str(work/"stock")],text=True)
    require(re.search(r"\bcall\s+0x"+f"{entry+clip_pos:x}"+r"\b",asm_main),"expected actual call to clip helper")
    st=False;hist=Counter()
    for row in v.decode().splitlines():
        m=re.fullmatch(r"// x86\[\d+\] (\w+) .* label=(-?\d+)",row)
        if not m:continue
        op,label=m.groups()
        if (op,label)==("label","1"): st=True
        if (op,label)==("label","2"): break
        if st and op!="label":hist[op]+=1
    nstack=len(re.findall(r"^\s*[0-9a-f]+:.*\[(?:rbp|rsp)[+-]",asm,re.M))
    require(hist["cmp"]==hist["cmp_imm"]==hist["setcc"]==hist["je"]==5 and nstack>0,"stock witness changed")
    print(json.dumps({
      "stock_elf_sha256":sha(image),"route":mode[0].decode(),
      "full_view_stream_verified_bytes":len(code),"stock_helper_bounds":[hex(entry+clip_pos),hex(entry+main_pos)],
      "stock_helper_bytes":main_pos-clip_pos,"stock_helper_sha256":sha(code[clip_pos:main_pos]),
      "stock_helper_selected_form_total":sum(hist.values()),"stock_helper_static_selected_forms":dict(hist),
      "stock_helper_explicit_rbp_rsp_memory_operand_sites":nstack,
      "scope":"exact static emitted helper, not dynamic counts or speed"} ,sort_keys=True,indent=2))

if __name__=="__main__": main(sys.argv[1])
