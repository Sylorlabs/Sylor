#!/usr/bin/env python3
"""Prepare exact pinned Sylor i64 relational emission correction."""
import argparse,difflib,hashlib,json,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ("root","work"):p.add_argument(k,type=Path)
a=p.parse_args();root,work=a.root.resolve(),a.work.resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
head="b287e04fe118595f577f877fae29f70bb87a8133"
assert git("rev-parse","HEAD")==head
assert not git("status","--porcelain","--untracked-files=no")
assert not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel")))
h=Path(__file__).resolve().parent
s=root/"selfhost/native/wasm.syl";orig=s.read_bytes()
assert sha(orig)=="faf94bf0b231f5c96ce6b06f4ef7dffb40e3cb1db46382b5b38a881d8a1cbe30"

def rep(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
initial="fn wo_bin_i64(buf: *ArrayList[u8], op: []u8) void {"
addition='''// Only used for comparisons with two proven signed i64 operands.
// These comparisons consume i64 values and produce an i32 predicate.
fn wo_cmp_i64_signed(buf: *ArrayList[u8], op: []u8) void {
    if (@strEq(op, "==")) { wb_push(buf, 81); return; } // i64.eq
    if (@strEq(op, "!=")) { wb_push(buf, 82); return; } // i64.ne
    if (@strEq(op, "<"))  { wb_push(buf, 83); return; } // i64.lt_s
    if (@strEq(op, ">"))  { wb_push(buf, 85); return; } // i64.gt_s
    if (@strEq(op, "<=")) { wb_push(buf, 87); return; } // i64.le_s
    if (@strEq(op, ">=")) { wb_push(buf, 89); return; } // i64.ge_s
}

'''
text=rep(orig.decode(),initial,addition+initial)
old='''            if (use64 == 1) {
                wo_bin_i64(buf, b.op);'''
new='''            if (use64 == 1) {
                if (@strEq(lty, "i64") && @strEq(rty0, "i64") &&
                    @strEq(lt, "i64") && @strEq(rt, "i64") && wasm_is_cmp_op(b.op) == 1) {
                    wo_cmp_i64_signed(buf, b.op);
                    return "bool";
                }
                wo_bin_i64(buf, b.op);'''
text=rep(text,old,new)
work.mkdir(parents=True)
overlay=work/"overlay"
overlay.mkdir()
for q in ("selfhost","std"):
    shutil.copytree(root/q,overlay/q,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready","*.elf","*.out"))
shutil.copy2(root/"sylor.mod",overlay)
t=overlay/"selfhost/native/wasm.syl";t.write_text(text)
driver=overlay/"selfhost/native/wasm_signed_compare_driver.syl"
shutil.copy2(h/"driver.syl",driver)
prefix="zag-poc/selfhost/native/wasm.syl"
patch="".join(difflib.unified_diff(orig.decode().splitlines(keepends=True),text.splitlines(keepends=True),
        fromfile="a/"+prefix,tofile="b/"+prefix,n=3))
(work/"i64-signed-comparisons.patch").write_text(patch)
print(json.dumps({"head":head,"source":sha(orig),"patched":sha(t.read_bytes()),
    "patch":sha(patch.encode()),"driver_source":sha(driver.read_bytes())},indent=2))
