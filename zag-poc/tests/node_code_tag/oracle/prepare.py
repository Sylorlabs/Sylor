#!/usr/bin/env python3
"""Prepare parser oracle and pristine timed frontend on one b287e04 snapshot."""
from pathlib import Path
import argparse, hashlib, re, shutil, subprocess, json

HEAD="b287e04fe118595f577f877fae29f70bb87a8133"
PINS={
  "selfhost/ast.syl":"9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7",
  "selfhost/parse.syl":"25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8",
}
NAMES=("fn_decl","let_","ret","if_","while_","break_","continue_","unsafe_",
       "assign","estmt","defer_","switch_","ilit","slit","id","bin","un","call",
       "idx","fld","slit_","cast_","slice_","struct_","enum_","union_","link_dir","embed")
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("root",type=Path); p.add_argument("out",type=Path)
a=p.parse_args(); root,out=(x.resolve() for x in (a.root,a.out))
git=lambda *args: subprocess.check_output(["git","-C",root,*args],text=True).strip()
assert git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=no")
assert not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out)
for k,v in PINS.items(): assert hashlib.sha256((root/k).read_bytes()).hexdigest()==v,k
ast=(root/"selfhost/ast.syl").read_text()
un=re.search(r"^union Node \{(.*?)^\}",ast,re.M|re.S)
assert tuple(re.findall(r"^\s*([a-zA-Z_]\w*):",un[1],re.M))==NAMES
out.mkdir(parents=True)
def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
for mode,main in (("trace","trace-main.syl"),("timed","timed-main.syl")):
    snap=out/mode; snap.mkdir()
    for sub in ("selfhost","std"):
        shutil.copytree(root/sub,snap/sub,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready","*.out","*.elf","*.o"))
    shutil.copy2(root/"sylor.mod",snap)
    dest=snap/"selfhost/research_parser_frontend.syl"
    shutil.copy2(HERE/main,dest)
    if mode=="timed": continue
    parse=snap/"selfhost/parse.syl"
    s=parse.read_text()
    # A separate tag->ordinal classifier, not node_code (tag->semantic code).
    # Candidate allowlist must reject this helper. Capture ordinal *before*
    # alias normalization rewrites field nodes in place.
    helper="fn oracle_node_ordinal(n:*Node)i32{\n    return switch(n.*){\n"
    helper += "".join(f"        .{name}=>|_discard| {i},\n" for i,name in enumerate(NAMES))
    helper += "        else=>0-1\n    };\n}\n"
    helper += r'''
fn oracle_event(index:i32,direct:i32,n:*Node)void{
    let i:[]u8=_zag_i64_to_str(index as i64);
    _zag_print("E|");_zag_print(i);_zag_str_free(i);
    if(direct==1){
        _zag_print("|D|");
        let k:[]u8=_zag_i64_to_str(oracle_node_ordinal(n) as i64);
        _zag_println(k);_zag_str_free(k);
    }else{_zag_println("|C|-1");}
}
'''
    key="fn parser_mark(p:*Parser,node:*Node,start_index:i32) *Node{"
    s=replace(s,key,helper+"\n"+key)
    key=".stable_id=node_origin_stable_id(p.*.origin,span.start,span.end,node_code(node)),.exact=span_exact});"
    s=replace(s,key,key+"\n    oracle_event(p.*.origins.*.len-1,1,node);")
    key=".col=o.col,.byte_start=o.byte_start,.byte_end=o.byte_end,.stable_id=o.stable_id,.exact=o.exact});"
    s=replace(s,key,key+"\n    oracle_event(origins.*.len-1,0,to);")
    parse.write_text(s)
    # AST (including node_code and Node layout) remains EXACT byte-for-byte.
    assert (snap/"selfhost/ast.syl").read_bytes()==(root/"selfhost/ast.syl").read_bytes()
shutil.copytree(HERE/"fixtures",out/"fixtures")
print(json.dumps({"head":HEAD,"pins":PINS,
                  "trace_source":str(out/"trace/selfhost/research_parser_frontend.syl"),
                  "timed_source":str(out/"timed/selfhost/research_parser_frontend.syl")},indent=2))
