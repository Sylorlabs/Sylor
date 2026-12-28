#!/usr/bin/env python3
"""Read the existing pinned, sectionless Sylor seed; no compiler build/execution."""
import argparse, hashlib, json, re, struct, subprocess
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("pinned_root",type=Path)
a=p.parse_args()
root=a.pinned_root.resolve()
paths={"znc":"498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef",
    "selfhost/lex.syl":"526fb7c31186be0a1d967890fe59c9084708076192e33d7e16d15a189b486cd1",
    "selfhost/parse.syl":"25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8",
    "selfhost/script_interpolation_parse.syl":"73b6a4952580e8a2c436cf3fbe4ad53ecbb12dd21d846d77da9d288fa05fae99"}
for path,want in paths.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==want,path
head=subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()
assert head=="b287e04fe118595f577f877fae29f70bb87a8133"
seed=root/"znc"; data=seed.read_bytes()
assert data[:6]==b"\x7fELF\x02\x01"
entry,at=struct.unpack_from("<QQ",data,24)
psz,pn=struct.unpack_from("<HH",data,54)
ph=[struct.unpack_from("<IIQQQQQQ",data,at+i*psz) for i in range(pn)]
_,_,fileoff,va,_,n,_,_=next(x for x in ph if x[:2]==(1,5))
assert fileoff==0 and va==0x400000 and n==0x7b5975
def ops(first,last):
    t=subprocess.check_output(["objdump","-D","-b","binary","-mi386:x86-64","-M","intel",
      "--no-show-raw-insn",f"--adjust-vma={va-fileoff:#x}",f"--start-address={first:#x}",
      f"--stop-address={last:#x}",str(seed)],text=True)
    return [(int(m[1],16)," ".join(m[2].split())) for m in re.finditer(
      r"^\s*([a-f0-9]+):\s*([^\r\n]+)",t,re.M)]
def verify(name,lo,hi,sites):
    q=dict(ops(lo,hi))
    assert all(q.get(addr)==inst for addr,inst in sites),(name,q)
    return q
tk=0x43a628
cur=0x468022
cc=0x468185
at_k=0x4681ff
adv=0x468373
get=0xb9c184
atops=verify("at_k",at_k,0x468290,[(0x46822a,"call 0x468185"),(0x46823d,"call 0x43a628"),(0x468246,"cmp rax,rcx")])
ccops=verify("cur_code",cc,at_k,[(0x4681b9,"call 0x468022"),(0x4681be,"mov rax,QWORD PTR [rax+0x0]"),(0x4681cf,"call 0x43a628")])
adops=verify("adv",adv,0x4685fc,[(0x4683ae,"call 0x468022"),(0x468430,"call 0x43a628"),(0x468447,"call 0x43a628"),(0x468468,"mov rax,0x4002594"),(0x4684af,"syscall")])
ro=next(x for x in ph if x[:2]==(1,4))
anchor=b"E0001: unexpected end of input while parsing source"
assert data.count(anchor)==1
assert data.index(anchor)-ro[2]+ro[3]==0x4002594
# This adjacent, diagnostic-anchored adv body calls the same cur and tk_code.
curops=verify("cur",cur,cc,[(0x4680b1,"lea r10,[rbp-0x78]"),(0x4680b8,"call 0xb9c184")])
getops=verify("get<Token>",get,0xb9c27b,[(0xb9c1b1,"mov rdx,0x38"),(0xb9c1b8,"imul rcx,rdx")])
def copied(q,m,M):
    fetch=[];put=[]
    for i,s in q.items():
        if not m<=i<M:continue
        if k:=re.fullmatch(r"mov rax,QWORD PTR \[rsi\+(0x[0-9a-f]+)\]",s):fetch.append(int(k[1],16))
        if k:=re.fullmatch(r"mov QWORD PTR \[rcx\+(0x[0-9a-f]+)\],rax",s):put.append(int(k[1],16))
    assert fetch==put==list(range(0,56,8)),(fetch,put)
    return fetch
getcopy=copied(getops,0xb9c1c2,0xb9c239)
curcopy=copied(curops,0x4680c0,0x468153)
counts_copy=[s for i,s in curops.items() if 0x46804f<=i<0x468079]
assert len(counts_copy)==6 and sum("QWORD PTR [rbp" in x for x in counts_copy)==3
trops=verify("tk_code",tk,0x43ad35,[(0x43ace9,"mov rax,0x0"),(0x43acf0,"mov r14,rax"),(0x43acf3,"mov rax,r14"),(0x43ad34,"ret")])
q=list(trops.items())
machine={}
for j,(addr,op) in enumerate(q):
    if m:=re.fullmatch(r"cmp rax,(0x[0-9a-f]+)",op):
        assert q[j+1][1].startswith("je ")
        target=int(q[j+1][1].split()[1],16)
        value=re.fullmatch(r"mov rax,(0x[0-9a-f]+)",trops[target])
        assert value is not None,(target,trops[target])
        machine[int(m[1],16)]=int(value[1],16)
lex=(root/"selfhost/lex.syl").read_text()
matches=re.search(r"enum Tk\s*\{(.*?)\}",lex,re.S)
assert matches
enums=[n.strip() for n in matches[1].split(",") if n.strip()]
function=lex.split("fn tk_code(",1)[1].split("// ── character classification",1)[0]
code={k:int(v) for k,v in re.findall(r"\.(\w+)\s*=>\s*(\d+)",function)}
assert len(enums)==len(code)==len(set(code.values()))==47
assert [machine[i] for i in range(47)]==[code[e] for e in enums]
assert len(machine)==47
assert sum((x==y)==(code[x]==code[y]) for x in enums for y in enums)==2209
assert code["Eof"]==0 and code["Str"]==4
other_early_str=verify("different Str user (not parser_lex)",0x4433e8,0x443580,
 [(0x443410,"call 0x43a628"),(0x443416,"mov rax,0x4"),(0x443423,"call 0x43a628"),
  (0x443444,"mov rax,0x3"),(0x443455,"jmp 0x443738")])
# Current source script_syntax.syl Str kind classifier returns class 3;
# script_interpolation_parse restore instead assigns t.val. Do not conflate.
no_interp_diag=[s for s in ["E0020","too many interpolation expressions",
    "malformed interpolation expression","unterminated interpolated string"] if s.encode() not in data]
assert len(no_interp_diag)==4
print(json.dumps({"scope":"existing historical checked-in seed; no build or timing; pinned source comparison",
 "origin":head,"sha256":paths,"seed_entry":hex(entry),"range_AT_K":[hex(at_k),"0x468290"],
 "at_k_calls":[[hex(i),s] for i,s in atops.items() if s.startswith("call ")],
 "cur_code_calls":[[hex(i),s] for i,s in ccops.items() if s.startswith("call ")],
 "cur_calls":[[hex(i),s] for i,s in curops.items() if s.startswith("call ")],
 "diagnostic_anchored_adv":hex(adv),"adv_calls":[[hex(i),s] for i,s in adops.items() if s.startswith("call ")],
 "tk_code_entry":hex(tk),"tk_code_code_bytes":0x43ad35-tk,"tk_code_comparisons":len(machine),
 "token_entry_stride_bytes":56,"get_token_words_snapshotted":getcopy,"cur_words_snapshotted":curcopy,
 "cur_copies_header_three_fields":counts_copy,"tk_code_eq_matches_on_named_variants":2209,
 "ordinal_code_pairs":[[i,name,machine[i]] for i,name in enumerate(enums)],
 "invalid_storage_source_model":{"unmatched_legacy_machine_return":0,
     "first_nonvariant_ordinal":47,"old_agrees_with_named_eof":True,"direct_ordinal_eq_would_agree":False,
     "not_executed":True},
 "str_classifier_calls_not_restore":[hex(i) for i in (0x443410,0x443423)],
 "interpolation_diagnostics_absent_from_seed":no_interp_diag,
 "interpolation_restore_machine_verified":False},indent=2))
