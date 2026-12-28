#!/usr/bin/env python3
"""Build one Wasm snapshot-borrow research fixture driver from pinned source."""
import argparse, difflib, hashlib, json, shutil, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
p.add_argument("work",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args(); root,work=a.root.resolve(),a.work.resolve()
here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
assert git("rev-parse","HEAD")=="b287e04fe118595f577f877fae29f70bb87a8133"
assert not git("status","--porcelain","--untracked-files=no")
assert not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel")))
pins={
"znc":"498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef",
"selfhost/parse.syl":"25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8",
"selfhost/typed.syl":"a67dca219fcada09b5f4f77930a90954c2d639d8d237065bda30fb6594823189",
"selfhost/sema.syl":"bdcdda5c0db2552fc6680810b92263a847477a76e31db344621ce00d66f314b9",
"selfhost/v2_edition.syl":"dfdb6dd34e61884e48bd158a3804fab1ad707b305c2495ce5f7d9353f04764f5",
"selfhost/native/wasm.syl":"faf94bf0b231f5c96ce6b06f4ef7dffb40e3cb1db46382b5b38a881d8a1cbe30",
"selfhost/native/znc.syl":"63bcf8026b4987ad66de5013d4443a40d09473612f469a965c9fb4e702dbe23f",
"selfhost/native/ncodegen_generics.syl":"601b47d3d86dee9edc4234c59f040bd737ca94589b3ba5c96b3c52ba35d14b5e",
}
for name,digest in pins.items(): assert sha((root/name).read_bytes())==digest, name
overlay=work/"overlay"; overlay.mkdir(parents=True)
for d in ("selfhost","std"):
    shutil.copytree(root/d,overlay/d,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready","*.out","*.elf"))

manifest=(root/"sylor.mod").read_text()
assert manifest.count('edition = "2026"')==1
# Compile diagnostic globals using the seed's edition-2027 machinery. This
# is the tool's overlay, not the ordinary edition-2026 programs it compiles.
for manifest_name in ("sylor.mod","zag.mod"):
    (overlay/manifest_name).write_text(manifest.replace('edition = "2026"','edition = "2027"'))

wa="selfhost/native/wasm.syl"; pa="selfhost/parse.syl"
wasm=(root/wa).read_text(); parse=(root/pa).read_text()
old='fn emit_wasm_dir(src: []u8, base_dir: []u8) ArrayList[u8] {\n    let decls: ArrayList[*Node] = parse_program_dir(src, base_dir);\n'
new='fn emit_wasm_decls(decls: ArrayList[*Node]) ArrayList[u8] {\n'
assert wasm.count(old)==1
w2=wasm.replace(old,new,1)+'\nfn emit_wasm_dir(src: []u8, base_dir: []u8) ArrayList[u8] {\n    return emit_wasm_decls(parse_program_dir(src, base_dir));\n}\n'
# Exact old WMod body (including error/report/return) must remain unchanged.
assert w2.split(new,1)[1].split('\n\nfn emit_wasm_dir(',1)[0].rstrip() == wasm.split(old,1)[1].rstrip()
resolve=parse.index("fn resolve_src(")
site=parse.index("\n    let normalized:ZsNormalized=",resolve)
p2=parse[:site]+'\n    if(wr_trace!=0){_zag_eprintln(_zag_str_concat("WUB|parse|",current_path));}'+parse[site:]
for source,dest in (
    ("            script_seen = 1;\n            if (is_root", "            wr_nonordinary=1;\n            script_seen = 1;\n            if (is_root"),
    ("                has_qual = 1;\n                if (!seen_has(aliases", "                has_qual = 1;\n                wr_nonordinary=1;\n                if (!seen_has(aliases"),
):
    assert p2.count(source)==1,source
    p2=p2.replace(source,dest,1)
ty="selfhost/typed.syl"; typed=(root/ty).read_text(); t2=typed
writes=(
    "n.* = Node{ .id = Ident{ .name = name, .local_signature = local } };",
    "n.*=result.*;",
    "n.*=mk_gcall(mk_ident(target),c.args,types).*;",
    'c.args.data[1]=mk_cast(c.args.data[1],"i64");',
    "c.callee.*=mk_ident(helper).*;",
    'n.*=mk_gcall(mk_ident("script_map_index_checked"),args,types).*;',
    'node.*=mk_estmt(mk_gcall(mk_ident("script_map_set_checked"),args,types)).*;',
    "l.expr.*=mk_gcall(map_call.callee,map_call.args,types).*;",
)
for site in writes:
    assert t2.count(site)==1,site
    t2=t2.replace(site,"wr_dirty=1; "+site,1)

edits=[(wa,wasm,w2),(pa,parse,p2),(ty,typed,t2)]
for name,prev,text in edits: (overlay/name).write_text(text)
diff="".join("".join(difflib.unified_diff(prev.splitlines(keepends=True),text.splitlines(keepends=True),
        "a/"+name,"b/"+name)) for name,prev,text in edits)
(work/"pilot.patch").write_text(diff)
def between(text,a,b):
    assert text.count(a)==1 and text.count(b)==1
    return text[text.index(a):text.index(b)]
cli=(root/"selfhost/native/znc.syl").read_text()
gen=(root/"selfhost/native/ncodegen_generics.syl").read_text()
slice_src=between(gen,"fn cg_starts_with(","fn cg_is_fn_type(")

slice_src+=between(cli,"struct LoEnv {","// ── library linking helpers")
opwrite="n.* = lo_mk_call2(decode, b.l, b.r).*;"
assert slice_src.count(opwrite)==1
slice_src=slice_src.replace(opwrite, "wr_dirty=1; "+opwrite)

slice_src+=between(cli,"fn znc_arity_exempt(","// Validate, configure, and publish the exact parsed unit")
extra=overlay/"selfhost/native/wasm_borrow_check_slice.syl"; extra.write_text(slice_src)
driver="selfhost/native/wasm_unit_borrow_driver.syl"
shutil.copy2(here/"driver.syl",overlay/driver)
shutil.copy2(here/"guard.syl",overlay/"selfhost/native/wasm_borrow_guard.syl")
out=work/"unit-borrow"
cmd=["timeout","220","taskset","-c",str(a.cpu),str(root/"znc"),driver,"--no-analyze","--no-zagd","--no-foreground-cache","-o",str(out)]
record={"origin":git("rev-parse","HEAD"),"source_pins":pins,"probe_driver_sha256":sha((overlay/driver).read_bytes()),
        "guard_sha256":sha((here/"guard.syl").read_bytes()),
        "verifier_recorded_write_sites":len(writes)+1,
        "verifier_slice_sha256":sha(slice_src.encode()),"patch_sha256":sha(diff.encode()),
        "emitter_body_sha256":sha(wasm.split(old,1)[1].encode()),"argv":cmd,
        "overlay_replacements":{n:sha(s.encode()) for n,_,s in edits}}
print(json.dumps(record,indent=2),flush=True)
t=time.monotonic_ns()
q=subprocess.run(cmd,cwd=overlay,capture_output=True)
record.update(returncode=q.returncode,elapsed_ns=time.monotonic_ns()-t)
if out.is_file():record.update(elf_sha256=sha(out.read_bytes()),elf_bytes=out.stat().st_size)
(work/"build-proof.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps({k:record.get(k) for k in ("returncode","elapsed_ns","elf_sha256","elf_bytes")}),flush=True)
print(q.stdout.decode(),end="");print(q.stderr.decode(),end="")
raise SystemExit(q.returncode)
