#!/usr/bin/env python3
"""Create pinned legacy and axis-staged standalone ray tracer variants."""
import argparse
from pathlib import Path
import hashlib

PINNED = {"syl":"133e2620ad970d7361184e6bf3ae8b6219f4cf103331ce9eb62bdfc7adc27ad5",
          "cpp":"711af746b8e5569e0eba97d2eaa691aa3537231ecbfbcedad476be19e133dfa9"}
SOURCE_RELATIVE = Path("benchmarks/rattle-head-to-head/equivalent_workloads/ray_tracer")


def once(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new)


def at_bench(s, marker, transform):
    a, sep, b = s.partition(marker)
    assert sep
    return a + sep + transform(b)


SLAB_SYL = """
// A closed interval packed as [hi32|lo32] within [1,65536000].
// Word value 1 is the empty interval (lo=1, hi=0).
extern fn _zag_malloc(n:i32) *i8 @alloc @panic;
extern fn _zag_free(p:*i8) void @alloc;
fn axis_slab(origin:i64,d:i64,c:i64,rp:i64) i64 {
    let mn:i64=c-rp;
    let mx:i64=c+rp;
    if(d==0) {
        if(origin<mn||origin>mx){return 1;}
        return (65536000<<32)|1;
    }
    let lo:i64=qdiv(mn-origin,d);
    let hi:i64=qdiv(mx-origin,d);
    if(lo>hi){let tmp:i64=lo;lo=hi;hi=tmp;}
    if(lo<1){lo=1;}
    if(hi>65536000){hi=65536000;}
    if(lo>hi){return 1;}
    return (hi<<32)|lo;
}
fn axis_fill(t:*i64,ox:i64,oy:i64,oz:i64) void {
    let i:i32=0;
    while(i<128) {
        let d:i64=((i-64) as i64)*1024;
        let k:i32=0;
        while(k<8) {
            let rp:i64=sphere_r(k)+8;
            t[i*8+k]=axis_slab(ox,d,sphere_cx(k),rp);
            t[i*8+k+1024]=axis_slab(oy,0-d,sphere_cy(k),rp);
            k=k+1;
        }
        i=i+1;
    }
    let k:i32=0;
    while(k<8){t[2048+k]=axis_slab(oz,65536,sphere_cz(k),sphere_r(k)+8);k=k+1;}
}
fn axis_hit(a:i64,b:i64,c:i64,limit:i64) i32 {
    let lo:i64=a&4294967295;
    let hi:i64=a>>32;
    let l:i64=b&4294967295;
    let h:i64=b>>32;
    if(l>lo){lo=l;}
    if(h<hi){hi=h;}
    l=c&4294967295;
    h=c>>32;
    if(l>lo){lo=l;}
    if(h<hi){hi=h;}
    if(limit<hi){hi=limit;}
    if(lo<=hi){return 1;}
    return 0;
}
"""

SLAB_CPP = """
// Exactly the staged representation used by Sylor, with no widened reads.
static inline int64_t axis_slab(int64_t o,int64_t d,int64_t c,int64_t rp) {
    const int64_t mn=c-rp, mx=c+rp;
    if(d==0) { if(o<mn||o>mx) return 1; return (INT64_C(65536000)<<32)|1; }
    int64_t lo=qdiv(mn-o,d), hi=qdiv(mx-o,d);
    if(lo>hi){const int64_t tmp=lo;lo=hi;hi=tmp;}
    if(lo<1)lo=1;
    if(hi>65536000)hi=65536000;
    if(lo>hi)return 1;
    return (hi<<32)|lo;
}
static void axis_fill(int64_t *t,int64_t ox,int64_t oy,int64_t oz) {
    for(int i=0;i<128;++i){
        const int64_t d=int64_t(i-64)*1024;
        for(int k=0;k<8;++k){
            const auto s=SPHERES[k];
            t[i*8+k]=axis_slab(ox,d,s.cx,s.r+8);
            t[i*8+k+1024]=axis_slab(oy,-d,s.cy,s.r+8);
        }
    }
    for(int k=0;k<8;++k) t[2048+k]=axis_slab(oz,65536,SPHERES[k].cz,SPHERES[k].r+8);
}
static inline bool axis_hit(int64_t a,int64_t b,int64_t c,int64_t limit) {
    int64_t lo=a&4294967295LL, hi=a>>32, l=b&4294967295LL, h=b>>32;
    if(l>lo)lo=l;
    if(h<hi)hi=h;
    l=c&4294967295LL; h=c>>32;
    if(l>lo)lo=l;
    if(h<hi)hi=h;
    if(limit<hi)hi=limit;
    return lo<=hi;
}
"""

CONTROL = """
// Bounded native transport and branch controls; synthetic qdiv only when safe.
fn axis_controls() i32 {
    let global:i64=(65536000<<32)|1;
    if(axis_slab(4,0,4,0)!=global){return 71;}
    if(axis_slab(5,0,4,0)!=1){return 72;}
    let pos:i64=axis_slab(0,65536,100,40);
    let neg:i64=axis_slab(0,0-65536,0-100,40);
    if(pos!=((140<<32)|60)||neg!=pos){return 73;}
    if(axis_hit(pos,global,global,59)!=0||axis_hit(pos,global,global,60)!=1){return 74;}
    if(axis_hit(global,1,global,65536000)!=0){return 75;}
    if(axis_slab(0,65536,65536000,1)!=global+65535998){return 76;}
    if(axis_slab(0,65536,-100,40)!=1){return 77;}
    return 0;
}
"""


def guards_in_transform(s, language):
    if language == "syl":
        start = "    let total_hits: i64 = 0;"
        alloc = "    let tab:*i64=_zag_malloc(16448) as *i64;\n    if((tab as i64)==0){return 3;}\n"
        # The pinned fixture has constant projection and bounded immutable sphere/camera inputs.
        s=once(s,start,alloc+start)
        s=once(s,"        let oz: i64 = 0;","        let oz: i64 = 0;\n        axis_fill(tab,ox,oy,oz);")
        orig="aabb_hit_sphere(ox, oy, oz, dx, dy, dz, k, best_t) != 0"
        staged="axis_hit(tab[px*8+k],tab[1024+py*8+k],tab[2048+k],best_t) != 0"
        s=once(s,orig,staged)
        s=once(s,"    if (ok == 0) {","    _zag_free(tab as *i8);\n    if (ok == 0) {")
        return s
    start="    int64_t total_hits = 0;"
    s=once(s,start,"    auto *tab=static_cast<int64_t*>(std::malloc(16448));\n    if(!tab) return 3;\n"+start)
    s=once(s,"        int64_t oz = 0;","        int64_t oz = 0;\n        axis_fill(tab,ox,oy,oz);")
    s=once(s,"aabb_hit_sphere(ox, oy, oz, dx, dy, dz, k, best_t)",
           "axis_hit(tab[px*8+k],tab[1024+py*8+k],tab[2048+k],best_t)")
    s=once(s,"    if (!ok) {","    std::free(tab);\n    if (!ok) {")
    return s


def variant(language, s):
    s=s.replace("fn run_bench_mode" if language=="syl" else "static int run_bench_mode",
                (SLAB_SYL if language=="syl" else SLAB_CPP) +
                ("fn run_bench_mode" if language=="syl" else "static int run_bench_mode"),1)
    marker="fn run_bench_mode" if language=="syl" else "static int run_bench_mode"
    return at_bench(s,marker,lambda tail: guards_in_transform(tail,language))


def trace(s, language):
    if language=="syl":
        anchor="                checksum = (checksum * 131 + rgb + 1) & 281474976710655;"
        added="                _zag_println(_zag_i64_to_str((best_t<<28)|(((best_idx+1) as i64)<<24)|rgb));\n"
    else:
        anchor="                checksum = (checksum * 131 + rgb + 1) & MASK48;"
        added="                std::cout << ((best_t<<28)|(int64_t(best_idx+1)<<24)|rgb) << '\\n';\n"
    return once(s,anchor,added+anchor)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True,
                   help="generated fixture directory outside the compiler source tree")
    p.add_argument("--source-root",type=Path,default=Path(__file__).resolve().parents[2],
                   help="zag-poc checkout with the pinned benchmark sources")
    a=p.parse_args()
    root=a.source_root.resolve()
    out=a.out.resolve()
    if out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError("output must be outside the zag-poc source tree")
    original=root / SOURCE_RELATIVE
    planned={}
    for language,suffix in (("syl","zag"),("cpp","cpp")):
        path=original / f"ray_tracer.{suffix}"
        raw=path.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=PINNED[language]:
            raise ValueError(("unreviewed source; no output",path,digest))
        base=raw.decode()
        opt=variant(language,base)
        for label,src in (("base",base),("stage",opt)):
            planned[f"{label}.{language}"]=src
            planned[f"{label}-trace.{language}"]=trace(src,language)
        if language=="syl":
            planned["slab-controls.syl"]=once(opt,"fn main() i32 {",
                     CONTROL+"\nfn main() i32 { return axis_controls(); }\nfn unused_main() i32 {")
        print(path.name,digest)
    out.mkdir(parents=True,exist_ok=True)
    for name,content in planned.items():
        (out/name).write_text(content)


if __name__=="__main__":
    main()
