#!/usr/bin/env python3
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]);b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=="502a4d85abd949df1ba0cf3cbb40e226204fcf456ffe7f067bb77d3d65ee8410"
assert b[:6]==b"\x7fELF\x02\x01"
entry,at=struct.unpack_from("<QQ",b,24);es,z=struct.unpack_from("<HH",b,54)
ph=[struct.unpack_from("<IIQQQQQQ",b,at+i*es) for i in range(z)]
ro=next(x for x in ph if x[:2]==(1,4))
diag=b"E0001: unexpected end of input while parsing source"
assert b.count(diag)==1 and b.index(diag)-ro[2]+ro[3]==0x400366a
assert b.index(struct.pack("<I",0x400366a))+0x400000==0x459902
def ops(first,last):
    t=subprocess.check_output(["objdump","-D","-b","binary","-mi386:x86-64","-M","intel",
      "--no-show-raw-insn","--adjust-vma=0x400000",f"--start-address={first:#x}",
      f"--stop-address={last:#x}",str(p)],text=True)
    return {int(m[1],16):" ".join(m[2].split()) for m in re.finditer(
      r"^\s*([a-f0-9]+):\s*([^\r\n]+)",t,re.M)}
def anchors(q,checks):
    assert all(q.get(addr)==inst for addr,inst in checks),(checks,q)
def calls(q):
    return {hex(a):s for a,s in q.items() if s.startswith("call")}
q=ops(0x45922b,0x459727)
anchors(q,[(0x4594b8,"je 0x4594f9"),(0x4594e8,"call 0x4591b6"),(0x4594f4,"jmp 0x459524"),
           (0x459511,"call 0x458fd9"),(0x459516,"mov rax,QWORD PTR [rax+0x0]"),
           (0x45956f,"je 0x4596ac"),(0x45966b,"je 0x4596a7"),
           (0x459684,"cmp rax,rcx"),(0x45969d,"jmp 0x459706"),
           (0x4596b9,"call 0x401b71"),(0x4596cc,"call 0x401b71")])
kind=ops(0x4591b6,0x45922b)
anchors(kind,[(0x4591cf,"mov rax,QWORD PTR [rax+0x0]"),(0x4591de,"mov rdx,0x38"),
    (0x4591e5,"imul rcx,rdx"),(0x4591ec,"mov rax,QWORD PTR [rax+0x0]")])
assert not calls(kind)
cur=ops(0x458fd9,0x45913c)
assert calls(cur)=={"0x45906f":"call 0x4d0217"}
def copies(source,first):
    put=[];get=[]
    for addr,s in source.items():
        if addr<first:continue
        if m:=re.fullmatch(r"mov rax,QWORD PTR \[rsi\+(0x[0-9a-f]+)\]",s):get.append(int(m[1],16))
        if m:=re.fullmatch(r"mov QWORD PTR \[rcx\+(0x[0-9a-f]+)\],rax",s):put.append(int(m[1],16))
    assert get==put==list(range(0,56,8)),(get,put)
    return get
get=ops(0x4d0217,0x4d0330)
# Cap the first routine at its real ret (the following routine is unrelated).
end_get=next(i for i,x in get.items() if x=="ret")
getc=copies({i:s for i,s in get.items() if i<=end_get},0x4d0217)
curc=copies(cur,0x459074)
assert all(not s.startswith("call") for i,s in q.items() if 0x459575<=i<=0x45969d)
print(json.dumps({"elf_sha256":hashlib.sha256(b).hexdigest(),"main_entry":hex(entry),
 "diagnostic_anchored_adv":"0x45980a","at_k_calls":calls(q),"P1_helper_calls":calls(kind),
 "P1_stride_bytes":56,"P1_kind_offset":0,"P0_cur_copy_offsets":curc,"P0_get_copy_offsets":getc,
 "E1_direct_compare":"0x459684","E1_core_has_no_call":True,"E1_keeps_bounds":True,
 "E0_mapping_calls":["0x4596b9","0x4596cc"],"note":"guarded single-image structural evidence, not instruction retirement"},indent=2))
