#!/usr/bin/env python3
"""One callsite diagnostic; preserves the table, helper definitions and ray logic."""
from pathlib import Path
from hashlib import sha256
import argparse

PIN = {
    "stage.syl":"06a8d216c8a667c263e069af225e8b7f2901f714ccc88db0b4910d563fcaafe1",
    "stage-trace.syl":"7b0092498d8bfc8d946f5b98525b04089d51eb09c02780a90151ab00ecad7f92",
}
CALLSITE = "                    if (axis_hit(tab[px*8+k],tab[1024+py*8+k],tab[2048+k],best_t) != 0) {"
INLINE = """                    let slab_a:i64=tab[px*8+k];
                    let slab_b:i64=tab[1024+py*8+k];
                    let slab_c:i64=tab[2048+k];
                    let slab_limit:i64=best_t;
                    let slab_lo:i64=slab_a&4294967295;
                    let slab_hi:i64=slab_a>>32;
                    let slab_l:i64=slab_b&4294967295;
                    let slab_h:i64=slab_b>>32;
                    if(slab_l>slab_lo){slab_lo=slab_l;}
                    if(slab_h<slab_hi){slab_hi=slab_h;}
                    slab_l=slab_c&4294967295;
                    slab_h=slab_c>>32;
                    if(slab_l>slab_lo){slab_lo=slab_l;}
                    if(slab_h<slab_hi){slab_hi=slab_h;}
                    if(slab_limit<slab_hi){slab_hi=slab_limit;}
                    if (slab_lo<=slab_hi) {"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("controls",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    tool_dir=Path(__file__).resolve().parent
    if tool_dir.parent.name == "tests":
        root=tool_dir.parent.parent
        out=a.out.resolve()
        if out.is_relative_to(root) or root.is_relative_to(out):
            raise ValueError("generated sources must stay outside the compiler source tree")
    plan={}
    for old,digest in PIN.items():
        original=(a.controls/old).read_bytes()
        actual=sha256(original).hexdigest()
        if actual != digest:
            raise ValueError(("unreviewed source; no output",old,actual))
        text=original.decode()
        if text.count(CALLSITE)!=1 or text.count(INLINE):
            raise ValueError(("non-unique callsite; no output",old))
        changed=text.replace(CALLSITE,INLINE)
        if changed.replace(INLINE,CALLSITE).encode()!=original:
            raise ValueError("non-local rewrite; no output")
        plan[old.replace("stage","inline",1)]=changed
        print(actual,old)
    a.out.mkdir(parents=True,exist_ok=True)
    for name,content in plan.items():
        (a.out/name).write_text(content)
        print(sha256(content.encode()).hexdigest(),name)


if __name__=="__main__":
    main()
