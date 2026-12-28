#!/usr/bin/env python3
"""Build an unbuilt, exact-pin instrumentation overlay. No production edits."""
import argparse
import hashlib
import subprocess
import tarfile
import tempfile
from pathlib import Path

PIN = "b287e04fe118595f577f877fae29f70bb87a8133"
PINS = {
    "std/list.syl": "002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608",
    "selfhost/native/ncodegen_generics.syl": "601b47d3d86dee9edc4234c59f040bd737ca94589b3ba5c96b3c52ba35d14b5e",
    "selfhost/native/ncodegen.syl": "49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443",
    "selfhost/native/isa.syl": "8a29fea7539d0266343c0126b280c5c170f2d20c0ea1cab21f85f65e964610b7",
    "znc": "498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef",
}
DRIVER = "a8cc9e2329b512f50fee92d0337e195644e03815f722cd0daa607a87a1cf1d3f"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rep(s, old, new):
    if s.count(old) != 1:
        raise ValueError(("expected exactly one anchor", old[:100], s.count(old)))
    return s.replace(old, new, 1)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pinned", type=Path)
    ap.add_argument("overlay", type=Path)
    a = ap.parse_args()
    root, dst = a.pinned.resolve(), a.overlay.resolve()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
    if git("rev-parse", "HEAD") != PIN or dst.exists() or dst.is_relative_to(root):
        ap.error("exact pinned source and a new overlay outside it required")
    pref = git("rev-parse", "--show-prefix").rstrip("/")
    tree = f"{PIN}:{pref}" if pref else PIN
    top = git("rev-parse", "--show-toplevel")
    with tempfile.TemporaryFile() as f:
        subprocess.run(["git", "-C", top, "archive", "--format=tar", tree],
                       stdout=f, check=True)
        f.seek(0)
        with tarfile.open(fileobj=f) as tf:
            tf.extractall(dst, filter="data")
    for name, want in PINS.items():
        got = sha(dst/name)
        if got != want:
            raise ValueError((name, got, want))
    here = Path(__file__).resolve().parent
    if sha(here/"driver.syl") != DRIVER:
        raise ValueError("focused verifier changed")
    native = dst/"selfhost/native"
    (native/"research_len_shadow.syl").write_bytes((here/"driver.syl").read_bytes())
    p = native/"ncodegen_generics.syl"
    s = p.read_text()
    helpers = """
// Read-only research observer. Match exactly the canonical unqualified template
// and its backend-mangled children; Python separately pins f.origin bytes.
fn lens_exact_list_origin(path:[]u8)i32 {
    let suffix:[]u8="std/list.syl";
    if(path.len<suffix.len){return 0;}
    let start:i32=path.len-suffix.len;
    if(start>0&&path[start-1]!=47){return 0;}
    return @strEq(path[start..],suffix) as i32;
}
fn lens_experiment_on()i32{
    return @strEq(_zag_getenv("SYLOR_LEN_SHADOW"),"1") as i32;
}
fn lens_note(kind:[]u8,origin:[]u8,mangled:[]u8,ty:[]u8,number:i64)void{
    let out:[]u8=_zag_str_concat("LENS|",kind);
    out=_zag_str_concat(out,_zag_str_concat("|",origin));
    out=_zag_str_concat(out,_zag_str_concat("|",mangled));
    out=_zag_str_concat(out,_zag_str_concat("|",ty));
    _zag_eprintln(_zag_str_concat(out,_zag_str_concat("|",_zag_i64_to_str(number))));
}
"""
    marker = "// Walk an expression, registering generic FN instances (foo[T](..) calls)."
    s = rep(s, marker, helpers+"\n"+marker)
    marker = "                        let cb: ArrayList[*Node] = cg_clone_block(f.body, f.tparams, c.targs);"
    s = rep(s, marker, marker+"""
                        if(@strEq(f.name,"len")&&lens_exact_list_origin(f.origin)==1&&
                           f.tparams.len==1&&c.targs.len==1&&lens_experiment_on()==1){
                            lens_note("clone",f.origin,mangled,c.targs.data[0],cb.len as i64);
                        }""")
    marker = "                    cg_inst_body(&e, f2.body, decls);"
    s = rep(s, marker, marker+"""
                    if(cg_starts_with(f2.name,"len_")==1&&lens_exact_list_origin(f2.origin)==1&&
                       lens_experiment_on()==1){
                        lens_note("visit",f2.origin,f2.name,"",f2.body.len as i64);
                    }""")
    p.write_text(s)
    p = native/"ncodegen.syl"
    s = p.read_text()
    marker = "                        cg_lower_fn(&out, f, lbl, syms, &cg);"
    s = rep(s, marker, """
                        let lens_begin:i32=out.len;
"""+marker+"""
                        if(cg_starts_with(f.name,"len_")==1&&lens_exact_list_origin(f.origin)==1&&
                           f.params.len==1&&lens_experiment_on()==1){
                            lens_note("lower",f.origin,f.name,f.params.data[0].pty,(out.len-lens_begin) as i64);
                            let lens_i:i32=lens_begin;
                            while(lens_i<out.len){
                                let li:Instr=out.data[lens_i];
                                let lens_k:[]u8=_zag_i64_to_str(li.kind as i64);
                                let lens_d:[]u8=_zag_i64_to_str(li.dst as i64);
                                let lens_s:[]u8=_zag_i64_to_str(li.src as i64);
                                let lens_a:[]u8=_zag_i64_to_str(li.imm);
                                let lens_b:[]u8=_zag_i64_to_str(li.disp as i64);
                                let lens_l:[]u8=_zag_i64_to_str(li.lbl as i64);
                                let lens_payload:[]u8=_zag_str_concat(lens_k,_zag_str_concat(",",lens_d));
                                lens_payload=_zag_str_concat(lens_payload,_zag_str_concat(",",lens_s));
                                lens_payload=_zag_str_concat(lens_payload,_zag_str_concat(",",lens_a));
                                lens_payload=_zag_str_concat(lens_payload,_zag_str_concat(",",lens_b));
                                lens_payload=_zag_str_concat(lens_payload,_zag_str_concat(",",lens_l));
                                lens_note("ins",f.origin,f.name,lens_payload,(lens_i-lens_begin) as i64);
                                lens_i=lens_i+1;
                            }
                        }""".lstrip("\n"))
    p.write_text(s)
    print(dst, "exact source copied; trace stubs inserted; no compilation performed")

if __name__ == "__main__":
    main()
