"""Same-cell stencil experiment: make row addresses explicit, not a new algorithm."""
import argparse
from hashlib import sha256
from pathlib import Path
import re

from sylor_stencil_cone import make_syl, make_cpp

CURSOR = """fn jacobi_step(src:*f64,dst:*f64,nx:i32,ny:i32) void @realtime {
    let y:i64=1;
    let ymax:i64=(ny as i64)-1;
    let stride:i64=(nx as i64)*8;
    let row_src:i64=(src as i64)+stride;
    let row_dst:i64=(dst as i64)+stride;
    while(y<ymax){
        let cur:i64=row_src+8;
        let above:i64=cur-stride;
        let below:i64=cur+stride;
        let out:i64=row_dst+8;
        let end:i64=row_src+stride-8;
        while(cur<end){
            let c:f64=(cur as *f64).*;
            let nbr:f64=((cur-8) as *f64).*+((cur+8) as *f64).*+
                        (above as *f64).*+(below as *f64).*;
            (out as *f64).* = 0.5*c+0.125*nbr;
            cur=cur+8;
            above=above+8;
            below=below+8;
            out=out+8;
        }
        row_src=row_src+stride;
        row_dst=row_dst+stride;
        y=y+1;
    }
}
"""
CPP = """static void jacobi_step(const double* __restrict src,double* __restrict dst,int32_t nx,int32_t ny) {
    auto sr=src+nx;
    auto dr=dst+nx;
    for(int y=1;y<ny-1;++y,sr+=nx,dr+=nx){
        auto cur=sr+1;
        auto above=cur-nx;
        auto below=cur+nx;
        auto out=dr+1;
        auto end=sr+nx-1;
        for(;cur<end;++cur,++above,++below,++out){
            const double c=*cur;
            const double nbr=cur[-1]+cur[1]+*above+*below;
            *out=0.5*c+0.125*nbr;
        }
    }
}
"""


def replace(s, name, body):
    # Replace only the standalone pinned kernel, not loops in setup/checksum.
    return re.sub(name+r"[^\n]*\n.*?^}\n",lambda _:body,s,count=1,flags=re.S|re.M)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sylor",type=Path)
    p.add_argument("cpp",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    pins=((args.sylor,"bf83d7c0cb5e26076ef35a331b8b0d30c1be09ee3bc8c7f354c583505ebee791"),
          (args.cpp,"39c4adf9f5d8494ea90be3625b85c676368169bbd7cbf4e5f1543f73080b64bb"))
    for path,want in pins:
        if sha256(path.read_bytes()).hexdigest()!=want:
            p.error(f"unrecognized stencil contract source: {path}")
    args.out.mkdir(parents=True,exist_ok=True)
    syl=args.sylor.read_text()
    cpp=args.cpp.read_text()
    def widen(match):
        return match[0].replace("let y: i32","let y: i64").replace("let x: i32","let x: i64").replace(
            "let ymax: i32 = ny", "let ymax: i64 = (ny as i64)").replace(
            "let xmax: i32 = nx","let xmax: i64 = (nx as i64)").replace(
            "let row: i32 = y * nx","let row: i64 = y * (nx as i64)").replace(
            "let up: i32 = row - nx", "let up: i64 = row - (nx as i64)").replace(
            "let dn: i32 = row + nx", "let dn: i64 = row + (nx as i64)")
    wide=re.sub(r"fn jacobi_step\([^\n]*\n.*?^}\n",widen,syl,count=1,flags=re.S|re.M)
    cursor=replace(syl,r"fn jacobi_step\(",CURSOR)
    cursor_cpp=replace(cpp,r"static void jacobi_step\(",CPP)
    assert len({syl,wide,cursor})==3 and cursor_cpp!=cpp
    for mode,ext,src,gen in (
        ("indexed","syl",syl,make_syl),("wide","syl",wide,make_syl),
        ("cursor","syl",cursor,make_syl),("indexed","cpp",cpp,make_cpp),
        ("cursor","cpp",cursor_cpp,make_cpp)):
        for kind in ("perf","grid"):
            (args.out/f"{mode}-{kind}.{ext}").write_text(gen(src,False,kind=="grid"))


if __name__=="__main__":
    main()
