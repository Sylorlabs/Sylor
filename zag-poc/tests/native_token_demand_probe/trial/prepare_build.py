#!/usr/bin/env python3
"""Materialize the pinned, ordinary 2026 focused Token 2x2 frontend."""
import argparse, hashlib, json, re, shutil, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("pin",type=Path);p.add_argument("oracle",type=Path);p.add_argument("out",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args()
pin,oracle,out=(x.resolve() for x in (a.pin,a.oracle,a.out))
head="b287e04fe118595f577f877fae29f70bb87a8133"
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
git=lambda *q:subprocess.check_output(["git","-C",pin,*q],text=True).strip()
assert git("rev-parse","HEAD")==head and not git("status","--porcelain","--untracked-files=no")
assert sha(pin/"znc")=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert sha(pin/"selfhost/parse.syl")=="25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8"
assert not out.exists() and not out.is_relative_to(Path(git("rev-parse","--show-toplevel")))
subprocess.run(["python3","-B",str(oracle/"prepare.py"),str(pin),str(out)],check=True)
src=out/"trace"/"selfhost"
parse=src/"parse.syl";fmt=src/"fmt.syl";main=src/"research_parser_frontend.syl"
def rep(s,x,y,n=1):
    assert s.count(x)==n,(x,s.count(x),n)
    return s.replace(x,y)
s=parse.read_text()
s=rep(s,"    compact_cst:ZsCst,\n}","    compact_cst:ZsCst,\n    probe_flags:i32,\n}")
s=rep(s,"fn at_k(p: *Parser, k: Tk) bool { return cur_code(p) == tk_code(k); }",'''
fn probe_current_kind(p:*Parser,index:i32)Tk {return p.*.toks.data[index].kind;}
fn at_k(p: *Parser, k: Tk) bool {
    let flags:i32=p.*.probe_flags;
    if(flags<0||flags>7){return cur_code(p)==tk_code(k);}
    let index:i32=p.*.i;
    if(index<0||index>=p.*.toks.len){return cur_code(p)==tk_code(k);}
    let got:Tk=Tk.Eof;
    if((flags&1)!=0){got=probe_current_kind(p,index);}
    else{got=cur(p).kind;}
    if((flags&2)!=0){
        let a:i64=got as i64;let b:i64=k as i64;
        if(a>=0&&a<47&&b>=0&&b<47){return got==k;}
    }
    return tk_code(got)==tk_code(k);
}'''.strip())
# Preserve the old root API. Caller-owned settings through resolver/imports.
for name in ("resolve_src","load_module"):
    pattern=rf"^(fn {name}\([^\n]*origins:\*ArrayList\[NodeOrigin\])\) void \{{"
    s,n=re.subn(pattern,r"\1, probe_flags:i32) void {",s,flags=re.M)
    assert n==1,(name,n)
s=rep(s,",resources,origins);",",resources,origins,probe_flags);",11)
s=rep(s,", resources, origins);",", resources, origins, probe_flags);",5)
s=rep(s,",&resources,&origins);",",&resources,&origins,probe_flags);")
s=rep(s,".compact_source=src,.compact_cst=normalized.cst };",
    ".compact_source=src,.compact_cst=normalized.cst,.probe_flags=probe_flags };")
s=rep(s,"fn parse_compilation_unit_dir(src: []u8, base_dir: []u8) CompilationUnit {",
    "fn parse_compilation_unit_dir(src: []u8, base_dir: []u8) CompilationUnit {\n"
    "    return parse_compilation_unit_dir_probe(src,base_dir,0-1);\n}\n\n"
    "fn parse_compilation_unit_dir_probe(src: []u8, base_dir: []u8, probe_flags:i32) CompilationUnit {")
s=rep(s,"    oracle_event(p.*.origins.*.len-1,1,node);",
    "    if(p.*.probe_flags>=4){oracle_event(p.*.origins.*.len-1,1,node);}")
for x,y in [
    ("node_origin_clone(origins:*ArrayList[NodeOrigin],from:*Node,to:*Node)","node_origin_clone(origins:*ArrayList[NodeOrigin],from:*Node,to:*Node,probe_flags:i32)"),
    ("    oracle_event(origins.*.len-1,0,to);","    if(probe_flags>=4){oracle_event(origins.*.len-1,0,to);}"),
    ("origins:*ArrayList[NodeOrigin],suppress_module_error:i32)","origins:*ArrayList[NodeOrigin],suppress_module_error:i32,probe_flags:i32)"),
    ("node_origin_clone(origins,d,q);","node_origin_clone(origins,d,q,probe_flags);"),
    ("qualify_into(inner, qual, path, out,origins,(existing_module>=0) as i32);",
    "qualify_into(inner, qual, path, out,origins,(existing_module>=0) as i32,probe_flags);"),
]:
    s=rep(s,x,y)
parse.write_text(s)
f=fmt.read_text()
f=rep(f,"fn fmt_scan_file(src: []u8) FmtFile {","fn fmt_scan_file(src: []u8) FmtFile {\n"
    "    return fmt_scan_file_probe(src,0-1);\n}\n\nfn fmt_scan_file_probe(src: []u8, probe_flags:i32) FmtFile {")
f=rep(f,".compact_cst=compact_cst\n    };",".compact_cst=compact_cst,.probe_flags=probe_flags\n    };")
f=rep(f,"fn fmt_program(src: []u8) ArrayList[u8] {\n    let ff: FmtFile = fmt_scan_file(src);",
    "fn fmt_program(src: []u8) ArrayList[u8] {\n    return fmt_program_probe(src,0-1);\n}\n\n"
    "fn fmt_program_probe(src: []u8,probe_flags:i32) ArrayList[u8] {\n    let ff: FmtFile = fmt_scan_file_probe(src,probe_flags);")
fmt.write_text(f)
s=main.read_text()
s=rep(s,'@import("parse.syl")','@import("parse.syl")\n@import("fmt.syl")')
lex=(src/"lex.syl").read_text()
enums=[x.strip() for x in re.search(r"enum Tk\s*\{(.*?)\}",lex,re.S)[1].split(",") if x.strip()]
assert len(enums)==47
synth="""fn probe_enums(flags:i32)i32{
    let all:ArrayList[Tk]=make[Tk](47);
"""+''.join(f"    push[Tk](&all,Tk.{name});\n" for name in enums)+"""
    let toks:ArrayList[Token]=make[Token](48);
    let r:ArrayList[ResolvedResource]=make[ResolvedResource](1);
    let o:ArrayList[NodeOrigin]=make[NodeOrigin](1);
    let cst:ZsCst=script_syntax_cst("");
    let i:i32=0;
    while(i<all.len){push[Token](&toks,mk(all.data[i],"",1,1,0,0));i=i+1;}
    push[Token](&toks,mk(Tk.Eof,"",1,0,0,0));
    let p:Parser=Parser{.toks=toks,.i=0,.closures=make[*Node](1),.cctr=0,.fn_eff="",
        .consts=make[[]u8](1),.unsafe_next=0,.pipe_op=1,.origin="<root>",.base_dir="",.source="",
        .resources=&r,.origins=&o,.origin_projection=make[ZsOriginSegment](1),.compact_source="",
        .compact_cst=cst,.probe_flags=flags};
    i=0;
    while(i<all.len){
        p.i=i;let j:i32=0;
        while(j<all.len){
            if(at_k(&p,all.data[j])!=(i==j)){return 3;}
            j=j+1;
        }
        _zag_print("K");oracle_num(i as i64);oracle_num(tk_code(all.data[i]) as i64);_zag_println("");
        i=i+1;
    }
    p.i=47;
    if(!at_k(&p,Tk.Eof)||at_k(&p,Tk.Ident)){return 4;}
    _zag_println("PAIRS|2209|EOF|1");
    return 0;
}
"""
s=rep(s,"fn main()i32 {\n    if(_zag_argc()!=2){return 1;}\n"
    "    let path:[]u8=_zag_arg(1);let src:[]u8=_zag_read_file(path);\n"
    "    if(src.len<=0){return 2;}\n"
    "    let u:CompilationUnit=parse_compilation_unit_dir(src,oracle_dir(path));",
    synth+"""
fn main()i32 {
    if(_zag_argc()!=4){return 1;}
    let flag:[]u8=_zag_arg(1);let run:[]u8=_zag_arg(2);let path:[]u8=_zag_arg(3);
    let flags:i32=0;
    if(@strEq(flag,"00")||@strEq(flag,"20")||@strEq(flag,"21")){flags=0;}
    else if(@strEq(flag,"10")){flags=1;}else if(@strEq(flag,"01")){flags=2;}
    else if(@strEq(flag,"11")){flags=3;}else if(@strEq(flag,"st")){flags=0-1;}
    else{return 1;}
    if(@strEq(run,"enum")){return probe_enums(flags);}
    if(!@strEq(run,"trace")&&!@strEq(run,"small")&&!@strEq(run,"fmt")){return 1;}
    let bytes:[]u8=_zag_read_file(path);
    if(bytes.len<0){return 2;}
    if(@strEq(run,"fmt")){let f:ArrayList[u8]=fmt_program_probe(bytes,flags);_zag_print(f.data[0..f.len]);return 0;}
    if(@strEq(run,"trace")){
        if(flags<0){return 1;}
        flags=flags+4;
    }
    let u:CompilationUnit=parse_compilation_unit_dir_probe(bytes,oracle_dir(path),flags);
    if(@strEq(run,"small")){
        _zag_print("UNIT");oracle_num(u.decls.len as i64);oracle_num(u.modules.len as i64);
        oracle_num(u.imports.len as i64);oracle_num(u.resources.len as i64);oracle_num(u.origins.len as i64);
        if(u.origins.len>0){
            oracle_num(u.origins.data[0].stable_id);oracle_num(u.origins.data[u.origins.len/2].stable_id);
            oracle_num(u.origins.data[u.origins.len-1].stable_id);
        }else{oracle_num(0);oracle_num(0);oracle_num(0);}
        _zag_println("");return 0;
    }""")
main.write_text(s)
cmd=["timeout","150","taskset","-c",str(a.cpu),str(pin/"znc"),
     "selfhost/research_parser_frontend.syl","--no-analyze","--no-zagd","--no-foreground-cache",
     "-o",str(out/"token-probe")]
proof={"head":head,"seed_sha256":sha(pin/"znc"),"argv":cmd,
    "driver_sha256":sha(main),"parser_sha256":sha(parse),"formatter_sha256":sha(fmt)}
print(json.dumps(proof,indent=2),flush=True)
t=time.monotonic_ns()
q=subprocess.run(cmd,cwd=src.parent,capture_output=True)
proof.update(returncode=q.returncode,elapsed_ns=time.monotonic_ns()-t)
if (out/"token-probe").is_file():proof["elf_sha256"]=sha(out/"token-probe")
(out/"build-proof.json").write_text(json.dumps(proof,indent=2)+"\n")
print(q.stdout.decode(),end="");print(q.stderr.decode(),end="");print(json.dumps(proof),flush=True)
raise SystemExit(q.returncode)
