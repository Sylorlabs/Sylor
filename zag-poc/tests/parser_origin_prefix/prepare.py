#!/usr/bin/env python3
"""Prepare one exact non-security stable-ID prefix reuse on pinned Sylor."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys

p=argparse.ArgumentParser(description=__doc__)
for k in ("root","oracle","baseline","out"):p.add_argument(k,type=Path)
a=p.parse_args()
root,oracle,baseline,out=(getattr(a,k).resolve() for k in ("root","oracle","baseline","out"))
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda *args:subprocess.check_output(["git","-C",root,*args],text=True).strip()
pin="b287e04fe118595f577f877fae29f70bb87a8133"
assert git("rev-parse","HEAD")==pin and not git("status","--porcelain","--untracked-files=no")
assert not out.exists() and not out.is_relative_to(Path(git("rev-parse","--show-toplevel")))
orig_parse="25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8"
orig_fmt="bd70529f53632ec576acf56582634a4ecd86f275f237ae2c70a75a0008e0f4c0"
orig_clone="73b6a4952580e8a2c436cf3fbe4ad53ecbb12dd21d846d77da9d288fa05fae99"
orig_ast="9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7"
pins={"parse.syl":orig_parse,"fmt.syl":orig_fmt,"script_interpolation_parse.syl":orig_clone,"ast.syl":orig_ast}
for name,digest in pins.items():assert sha((root/"selfhost"/name).read_bytes())==digest,name
sites=git("grep","-n","-E","(^|[^[:alnum:]_])Parser[[:space:]]*\\{","--","*.syl").splitlines()
assert len(sites)==3 and [(x.split(":")[0],x.split(":")[1]) for x in sites]==[
    ("selfhost/fmt.syl","715"),("selfhost/parse.syl","18"),("selfhost/parse.syl","3101")],sites
original=(root/"selfhost/parse.syl").read_text()
key="fn node_origin_stable_id(module:[]u8,start:i32,end:i32,kind:i32)i64{"
legacy=original[original.index(key):original.index("\nstruct ParserOriginSpan")]
assert legacy.endswith("}\n")
# Use exactly the existing module loop and signed tail, not a reformulation.
key2="    h=(h ^ (start as i64))*1099511628211;"
start=legacy.index("    let h:i64")
middle=legacy.index(key2)
prefix=legacy[start:middle]+"    return h;\n"
tail=legacy[middle:legacy.rindex("}")]
helpers='''// Parser-only memo of invariant module bytes for legacy origin IDs.
// Keep the original public/compatibility helper as a literal fallback oracle.
fn parser_origin_prefix(module:[]u8)i64{
'''+prefix+'''}

fn parser_origin_finish(prefix:i64,start:i32,end:i32,kind:i32)i64{
    let h:i64=prefix;
'''+tail+'''}
'''
constructor=".origin = current_path, .base_dir = base_dir"
field="    origin:   []u8,                // module currently being parsed"
fmt_ctor='.pipe_op = 1, .origin = "", .base_dir = ""'
rec="    push[NodeOrigin](p.*.origins,NodeOrigin{.node=node,.module=p.*.origin,"
old=".stable_id=node_origin_stable_id(p.*.origin,span.start,span.end,node_code(node)),.exact=span_exact});"
def replace(s,x,y):
    assert s.count(x)==1,(x,s.count(x))
    return s.replace(x,y)
out.mkdir(parents=True)
sources=out/"candidate"
subprocess.run([sys.executable,oracle/"prepare.py",root,sources],check=True,stdout=subprocess.DEVNULL)
records={}
for mode in ("trace","timed"):
    host=sources/mode/"selfhost"
    base=baseline/mode/"selfhost"
    names=set(pins)|{"research_parser_frontend.syl"}
    for name in names:assert (host/name).read_bytes()==(base/name).read_bytes(),(mode,name)
    parse=host/"parse.syl"
    src=parse.read_text()
    src=replace(src,field,field+"\n    origin_id_prefix:i64,          // immutable prefix paired with origin")
    src=replace(src,constructor,".origin = current_path, .origin_id_prefix=parser_origin_prefix(current_path), .base_dir = base_dir")
    src=replace(src,legacy,legacy+"\n"+helpers+"\n")
    added="""    let origin_kind:i32=node_code(node);
    let origin_id:i64=parser_origin_finish(p.*.origin_id_prefix,span.start,span.end,origin_kind);
"""
    if mode=="trace":added+="""    // Correctness-only dual execution; never present in timed frontend.
    if(origin_id!=node_origin_stable_id(p.*.origin,span.start,span.end,origin_kind)){
        _zag_eprintln("parser origin prefix does not match the legacy result");
        _zag_exit(39);
    }
"""
    src=replace(src,rec,added+rec)
    src=replace(src,old,".stable_id=origin_id,.exact=span_exact});")
    assert legacy in src
    parse.write_text(src)
    fmt=host/"fmt.syl"
    fmt.write_text(replace(fmt.read_text(),fmt_ctor,
                          '.pipe_op = 1, .origin = "", .origin_id_prefix=parser_origin_prefix(""), .base_dir = ""'))
    assert sha((host/"ast.syl").read_bytes())==orig_ast
    assert sha((host/"script_interpolation_parse.syl").read_bytes())==orig_clone
    records[mode]={name:sha((host/name).read_bytes()) for name in sorted(names)}
# Exercise the actual formatter constructor against the traced legacy ID per mark.
control=out/"controls";control.mkdir()
for flavor,snapshot in (("base",baseline),("prefix",sources)):
    fmt=Path(os.path.relpath(snapshot/"trace/selfhost/fmt.syl",control))
    program=(Path(__file__).resolve().parent/"formatter.syl").read_text()
    program=replace(program,"PINNED_FMT_IMPORT",str(fmt))
    (control/f"{flavor}-formatter.syl").write_text(program)
(out/"source-manifest.json").write_text(json.dumps({"head":pin,"baseline":pins,"candidate":records,
    "legacy_helper_sha256":sha(legacy.encode()),"known_constructors":sites},indent=2)+"\n")
print(json.dumps(records,indent=2))
