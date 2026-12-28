#!/usr/bin/env python3
"""Build a pinned guarded Jacobi reuse diagnostic, not a compiler pass."""
import argparse
from pathlib import Path
from sylor_row_cursor import CURSOR, CPP, replace

# Signed positive address arithmetic only. This guard establishes disjointness,
# not memory liveness or capacity. The fixture's owner supplies live buffers.
GUARD = """fn window_disjoint(a:i64,b:i64,nx:i32,ny:i32) i32 @realtime {
    if(nx<3||ny<3||nx>4096||ny>4096){return 0;}
    if(a<=0||b<=0||((a&7)!=0)||((b&7)!=0)){return 0;}
    let bytes:i64=(nx as i64)*(ny as i64)*8;
    if(a>9223372036854775807-bytes||b>9223372036854775807-bytes){return 0;}
    if(a+bytes<=b||b+bytes<=a){return 1;}
    return 0;
}
"""
CPP_GUARD = """static bool window_disjoint(uint64_t a,uint64_t b,int32_t nx,int32_t ny) {
    if(nx<3||ny<3||nx>4096||ny>4096||!a||!b||(a&7)||(b&7)) return false;
    const uint64_t bytes=uint64_t(nx)*uint64_t(ny)*8;
    const uint64_t max=0x7fff'ffff'ffff'ffffULL;
    if(a>max-bytes||b>max-bytes) return false;
    return a+bytes<=b||b+bytes<=a;
}
"""

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"unpinned input at {old!r}")
    return s.replace(old,new,1)

def parts():
    old=CURSOR.replace("jacobi_step(", "replay_step(",1)
    roll=CURSOR.replace("jacobi_step(", "window_step(",1)
    roll=once(roll, """        while(cur<end){
            let c:f64=(cur as *f64).*;
            let nbr:f64=((cur-8) as *f64).*+((cur+8) as *f64).*+
                        (above as *f64).*+(below as *f64).*;
            (out as *f64).* = 0.5*c+0.125*nbr;""", """        let c:f64=(cur as *f64).*;
        let left:f64=((cur-8) as *f64).*;
        while(cur<end){
            let right:f64=((cur+8) as *f64).*;
            let nbr:f64=left+right+(above as *f64).*+(below as *f64).*;
            (out as *f64).* = 0.5*c+0.125*nbr;
            left=c;
            c=right;""")
    wrapped=GUARD+old+roll+"""fn jacobi_step(src:*f64,dst:*f64,nx:i32,ny:i32) void @realtime {
    if(window_disjoint(src as i64,dst as i64,nx,ny)==1){
        window_step(src,dst,nx,ny);
    }else{
        replay_step(src,dst,nx,ny);
    }
}
"""
    old_c=CPP.replace("jacobi_step(","replay_step(",1).replace("__restrict ","")
    new_c=CPP.replace("jacobi_step(","window_step(",1)
    new_c=once(new_c, """        for(;cur<end;++cur,++above,++below,++out){
            const double c=*cur;
            const double nbr=cur[-1]+cur[1]+*above+*below;
            *out=0.5*c+0.125*nbr;""","""        double c=*cur;
        double left=cur[-1];
        for(;cur<end;++cur,++above,++below,++out){
            const double right=cur[1];
            const double nbr=left+right+*above+*below;
            *out=0.5*c+0.125*nbr;
            left=c;
            c=right;""")
    wrapped_c=CPP_GUARD+old_c+new_c+"""static void jacobi_step(const double* src,double* dst,int32_t nx,int32_t ny) {
    if(window_disjoint(reinterpret_cast<uintptr_t>(src),reinterpret_cast<uintptr_t>(dst),nx,ny))
        window_step(src,dst,nx,ny);
    else
        replay_step(src,dst,nx,ny);
}
"""
    return wrapped,wrapped_c

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("row_fixtures",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    s,c=parts()
    for suffix,base,new in (("syl",CURSOR,s),("cpp",CPP,c)):
        for kind in ("perf","grid"):
            old=(a.row_fixtures/f"cursor-{kind}.{suffix}").read_text()
            (a.out/f"window-{kind}.{suffix}").write_text(once(old,base,new))

if __name__=="__main__":
    main()
