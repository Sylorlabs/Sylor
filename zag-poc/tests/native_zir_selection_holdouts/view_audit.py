#!/usr/bin/env python3
"""Bind unchanged native view metadata to this exact fixture's compiled ELF."""
import json
from pathlib import Path
import re
import struct
import sys
from probe import sha,require


def main(work):
    work=Path(work).resolve()
    v=(work/"root-holdout.view").read_bytes()
    image=(work/"probe").read_bytes()
    m=re.search(rb"^// machine-code-hex=([0-9a-f]+)$",v,re.M)
    require(m and image[:6]==b"\x7fELF\x02\x01","missing mapped image")
    code=bytes.fromhex(m[1].decode())
    entry,phoff=struct.unpack_from("<QQ",image,24)
    entsize,count=struct.unpack_from("<HH",image,54)
    require(entsize==56,"unsupported ELF")
    mappings=[]
    for i in range(count):
        kind,flags,offset,base,_,sz,_,_=struct.unpack_from("<IIQQQQQQ",image,phoff+i*entsize)
        if kind==1 and flags&1 and base<=entry and entry+len(code)<=base+sz:
            mappings.append(offset+entry-base)
    require(len(mappings)==1 and image[mappings[0]:mappings[0]+len(code)]==code,"not actual ELF stream")
    functions={}
    for target in ("exact_utils__clamp","ordered_select","guarded_effect","guarded_divide","lowest_payload"):
        part=re.search(rb"^  func.func @"+target.encode()+rb"\(.*?^  \}",v,re.M|re.S)
        require(part is not None,target)
        segment=part[0].decode()
        m=re.search(r"zag.effects = (\d+).*zag.coverage_complete = ([01])",segment)
        require(m is not None,target)
        effects,coverage=map(int,m.groups())
        functions[target]={"effect_mask":effects,"coverage_complete":bool(coverage),
                           "has_divsi":"arith.divsi" in segment,"has_index":"zag.index" in segment,
                           "has_visible_memref_store":"memref.store" in segment}
    require(functions["guarded_effect"]["effect_mask"]==0 and
            not functions["guarded_effect"]["coverage_complete"] and
            not functions["guarded_effect"]["has_visible_memref_store"],"missing omitted-store witness")
    require(functions["guarded_divide"]["effect_mask"]!=0 and functions["guarded_divide"]["has_divsi"],
            "missing effectful closed arm")
    mode=re.search(rb"^// native-target=.*$",v,re.M)
    require(mode,"missing native route")
    print(json.dumps({"view_command":["znc","view","tests/probe.syl","--level","native","--no-zagd","--no-analyze","--no-foreground-cache"],
        "mapped_native_bytes":len(code),"elf_sha256":sha(image),"native_route":mode[0].decode(),
        "per_function":functions},sort_keys=True,indent=2))


if __name__=="__main__":main(sys.argv[1])
