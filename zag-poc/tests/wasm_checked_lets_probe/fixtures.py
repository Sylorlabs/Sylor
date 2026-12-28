#!/usr/bin/env python3
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("out",type=Path)
a=p.parse_args();out=a.out.resolve();out.mkdir()
# Each tuple: parameter width, return type, exact body, reviewed let/alias/operation counts.
tops={
 "alias-chain-i64":("i64","bool","let original:i64=a; let sum:i64=original+b; let same:i64=sum; let limit:i64=b; return same<limit;",(4,3,2)),
 "inline-i64":("i64","bool","return (a+b)<b;",(0,0,2)),
 "ssa-reuse-i32":("i32","bool","let sum:i32=a+b; let keep:i32=sum; let prod:i32=keep*b; return keep<=prod;",(3,1,3)),
 "bool-let-i64":("i64","bool","let less:bool=(a+b)<b; let copy:bool=less; let other:bool=a>=b; return copy!=other;",(3,1,4)),
 "alias-only-i64":("i64","i64","let first:i64=b; let second:i64=first; return second;",(2,2,0)),
 "identity-i64":("i64","i64","return b;",(0,0,0)),
 "alias-bound-i64":("i64","bool","let k1:i64=a+b; "+" ".join(f"let k{i}:i64=k{i-1};" for i in range(2,9))+" return k8<b;",(8,7,2)),
}
for k,(typ,rt,body,counts) in tops.items():
    sig=f"(a:{typ},b:{typ}){rt} {{ {body} }}\n"
    (out/(k+".syl")).write_text("fn main"+sig)
    wrap=f'''fn main()i32 {{
    if(_zag_argc()!=3){{return 10;}}
    let a:{typ}=_zag_str_to_i64(_zag_arg(1)) as {typ};
    let b:{typ}=_zag_str_to_i64(_zag_arg(2)) as {typ};
    print_i64(a as i64);
    print_i64(b as i64);
'''
    tail="    if(probe(a,b)){return 1;} return 0;\n}\n" if rt=="bool" else "    print_i64(probe(a,b) as i64); return 42;\n}\n"
    (out/(k+".native.syl")).write_text("fn probe"+sig+wrap+tail)
neg={
 "implicit-type":("fn main(a:i64,b:i64)bool {let t=a+b; return t<b;}","local-type-required"),
 "missing-init":("fn main(a:i64,b:i64)bool {let t:i64; return t<b;}","local-initializer-required"),
 "param-shadow":("fn main(a:i64,b:i64)bool {let a:i64=b; return a<b;}","local-shadowing"),
 "local-shadow":("fn main(a:i64,b:i64)bool {let t:i64=a; let t:i64=b; return t<b;}","local-shadowing"),
 "mutable-local":("fn main(a:i64,b:i64)bool {let t:i64=a; t=b; return t<b;}","body-not-immutable-let-prefix"),
 "forward-local":("fn main(a:i64,b:i64)bool {let t:i64=next; let next:i64=b; return t<b;}",None),
 "self-local":("fn main(a:i64,b:i64)bool {let t:i64=t; return t<b;}",None),
 "u64-local":("fn main(a:i64,b:i64)bool {let t:u64=a; return a<b;}","local-type-unsupported"),
 "float-local":("fn main(a:i64,b:i64)bool {let t:f64=a; return a<b;}","local-type-unsupported"),
 "mixed-width-init":("fn main(a:i64,b:i64)bool {let t:i32=a+b; return a<b;}",None),
 "same-type-cast-init":("fn main(a:i64,b:i64)bool {let t:i64=a as i64; return t<b;}","local-initializer-ssa-mismatch"),
 "erased-unary-init":("fn main(a:i64,b:i64)bool {let t:bool=!(a<b); return t;}","local-initializer-ssa-mismatch"),
 "call-init":("fn main(a:i64,b:i64)i64 {let t:i64=main(a,b); return t;}","local-initializer-ssa-mismatch"),
 "early-return":("fn main(a:i64,b:i64)bool {let t:i64=a; return t<b; return b<a;}","body-not-immutable-let-prefix"),
 "too-many-lets":("fn main(a:i64,b:i64)i64 {"+(" ".join(f"let k{i}:i64=a;" for i in range(1,10)))+" return k9;}","statement-bound"),
 "local-outside-prefix":("fn main(a:i64,b:i64)bool {if(a<b){let t:i64=a; return t<b;} return b<a;}","body-not-immutable-let-prefix"),
 "local-metadata":("fn main(a:i64,b:i64)bool {@cacheAlign(64) let t:i64=a; return t<b;}","local-declaration-metadata"),
}
for k,(src,reason) in neg.items():(out/(k+".syl")).write_text(src+"\n")
mutants={"origin":"local-initializer-ssa-mismatch","type":"local-initializer-ssa-mismatch",
    "swap":"local-initializer-ssa-mismatch","false-predicate":"refusal 16",
    "wrong-return":"refusal 17","undef":"refusal 13","duplicate":"refusal 13",
    "coverage":"refusal 11","transform":"refusal 11","rebind-local":"refusal 16"}
(out/"cases.json").write_text(json.dumps({"positive":tops,
    "source_refusals":{k:v[1] for k,v in neg.items()},"ssa_mutants":mutants},indent=2)+"\n")
