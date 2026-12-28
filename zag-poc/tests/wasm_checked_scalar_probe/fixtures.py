#!/usr/bin/env python3
"""Dynamic positive inputs and independent source/authority refusal fixtures."""
from pathlib import Path
import argparse,json
p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path)
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True)
ok={
 "wrapped-i64":("i64","bool","(a+b)<b"),
 "wrapped-i64-submul":("i64","i64","(a-b)*b"),
 "wrapped-i32":("i32","bool","(a*b)>=a"),
 "wrapped-i32-ret":("i32","i32","(a+b)-b"),
 "bool-composition":("i64","bool","((a+b)<b)!=((a-b)>=a)"),
 "param-identity":("i64","i64","b"),
}
relations={"eq":"==","ne":"!=","lt":"<","gt":">","le":"<=","ge":">="}
for width in ("i32","i64"):
    for name,op in relations.items():
        ok[f"{width}-relation-{name}"]=(width,"bool",f"a{op}b")
for k,(typ,result,expr) in ok.items():
    sig=f"(a:{typ},b:{typ}){result} {{ return {expr}; }}\n"
    (out/(k+".syl")).write_text("fn main"+sig)
    argv=f'''fn main()i32 {{
    if(_zag_argc()!=3){{return 10;}}
    let a:{typ}=_zag_str_to_i64(_zag_arg(1)) as {typ};
    let b:{typ}=_zag_str_to_i64(_zag_arg(2)) as {typ};
    print_i64(a as i64);
    print_i64(b as i64);
'''
    tail="    if(probe(a,b)){return 1;}return 0;\n}\n" if result=="bool" else "    print_i64(probe(a,b) as i64);return 42;\n}\n"
    (out/(k+".native.syl")).write_text("fn probe"+sig+argv+tail)
bad={
 "u64":"fn main(a:u64,b:u64)bool {return (a+b)<b;}\n",
 "mixed":"fn main(a:i64,b:i32)bool {return a<b;}\n",
 "mixed-unused":"fn main(a:i64,b:i32)i64 {return a;}\n",
 "float":"fn main(a:f64,b:f64)bool {return (a+b)<b;}\n",
 "bool-params":"fn main(a:bool,b:bool)bool {return a==b;}\n",
 "erased-unary":"fn main(a:i64,b:i64)bool {return !(a<b);}\n",
 "unary-minus":"fn main(a:i64,b:i64)bool {return (-a)<b;}\n",
 "same-type-cast":"fn main(a:i64,b:i64)bool {return (a as i64)<b;}\n",
 "call":"fn main(a:i64,b:i64)bool {return main(a,b);}\n",
 "other-func":"fn extra(a:i64)i64 {return a;} fn main(a:i64,b:i64)bool {return extra(a)<b;}\n",
 "locals":"fn main(a:i64,b:i64)bool {let c:i64=a+b;return c<b;}\n",
 "literal":"fn main(a:i64,b:i64)bool {return a<12;}\n",
 "divide":"fn main(a:i64,b:i64)bool {return (a/b)<b;}\n",
 "structured":"fn main(a:i64,b:i64)bool {if(a<b){return a<b;} return b<a;}\n",
 "bad-return":"fn main(a:i64,b:i64)i64 {return a<b;}\n",
 "annotation":"@realtime fn main(a:i64,b:i64)bool {return a<b;}\n",
 "ssa-param-collision":"fn main(v1:i64,b:i64)bool {return (v1+b)<b;}\n",
 "import":'@import("support.syl")\nfn main(a:i64,b:i64)bool {return a<b;}\n',
 "no-main":"fn notmain(a:i64,b:i64)bool {return a<b;}\n",
}
(out/"support.syl").write_text("fn helper(a:i32)i32{return a;}\n")
for k,src in bad.items():(out/(k+".syl")).write_text(src)
(out/"edition-2027").mkdir()
(out/"edition-2027"/"sylor.mod").write_text('name = "test-edition"\nedition = "2027"\n')
(out/"edition-2027"/"input.syl").write_text((out/"wrapped-i64.syl").read_text())
bad["edition-2027/input"]="module edition explicitly out of scope"
mutants=("origin","type","swap","false-predicate","wrong-return","undef","duplicate","coverage","transform")
(out/"cases.json").write_text(json.dumps({"positive":ok,"source_refusals":list(bad),"candidate_corruptions":mutants},indent=2)+"\n")
