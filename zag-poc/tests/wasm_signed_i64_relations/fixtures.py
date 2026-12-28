#!/usr/bin/env python3
"""Generate predicates with two explicit dynamic i64 operands, no large Sylor literals."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path)
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True)
ops={"eq":("==",83,81),"ne":("!=",84,82),"lt":("<",85,83),
     "gt":(">",87,85),"le":("<=",89,87),"ge":(">=",91,89)}
def gen(name,wasm,native=None):
    t=out/(name+".syl");t.write_text(wasm)
    if native is not None:(out/(name+".native.syl")).write_text(native)
argv='''fn main()i32 {
    if(_zag_argc()!=3){return 10;}
    let a:i64=_zag_str_to_i64(_zag_arg(1));
    let b:i64=_zag_str_to_i64(_zag_arg(2));
'''
for name,(op,bad,good) in ops.items():
    body=f"(a:i64,b:i64)i32 {{ if(a {op} b){{return 1;}} return 0; }}\n"
    gen(name,"fn main"+body,
        "fn rel"+body+argv+"    print_i64(a);\n    print_i64(b);\n    return rel(a,b);\n}\n")
seen="fn seen(n:i64)i64 { print_i64(n); return n; }\n"
effect="(a:i64,b:i64)i32 { if(seen(a)<seen(b)){return 1;} return 0; }\n"
gen("call-order",seen+"fn main"+effect,seen+"fn rel"+effect+argv+"    return rel(a,b);\n}\n")
local="(a:i64,b:i64)i32 { let one:i64=1; let v:i64=a+one; if(v>=b){return 1;} return 0; }\n"
gen("typed-local-ge","fn main"+local,
    "fn rel"+local+argv+"    print_i64(a);\n    print_i64(b);\n    return rel(a,b);\n}\n")
gen("i32-gt","fn main(a:i32,b:i32)i32 { if(a>b){return 1;} return 0; }\n")
gen("f32-lt","fn main(a:f32,b:f32)i32 { if(a<b){return 1;} return 0; }\n")
gen("f64-ge","fn main(a:f64,b:f64)i32 { if(a>=b){return 1;} return 0; }\n")
gen("i64-add","fn main(a:i64,b:i64)i64 { return a+b; }\n")
gen("i64-call","fn keep(n:i64)i64 {return n;} fn main(a:i64,b:i64)i64 {return keep(a);}\n")
gen("u64-ge-scope","fn main(a:u64,b:u64)i32 { if(a>=b){return 1;} return 0; }\n")
gen("mixed-lt-scope","fn main(a:i64,b:i32)i32 { if(a<b){return 1;} return 0; }\n")
# Arithmetic is returned from lowering as u64 even when static inference
# predicts i64; preserve this preexisting unresolved signedness boundary.
gen("wide-arith-ge-scope","fn main(a:i64,b:i64)i32 { if(a+b>=b){return 1;} return 0; }\n")
(out/"spec.json").write_text(json.dumps({"ops":ops,"effect":"call-order","typed_local":"typed-local-ge",
    "passing_holdouts":["i32-gt","f32-lt","f64-ge","i64-add","i64-call"],
    "scope_holdouts":["u64-ge-scope","mixed-lt-scope","wide-arith-ge-scope"]},indent=2)+"\n")
