"""Generate two equivalent stencil plans and independent full-grid test inputs.

Narrow admission only: these pinned initializers set both interiors to +0,
the stencil reads radius one, boundaries are fixed, and no intermediate grid
is exposed. This is a research generator, not a general Sylor compiler pass.
"""
import argparse
from hashlib import sha256
from pathlib import Path

SYL_STEP = """
fn cone_span(src:*f64,dst:*f64,row:i32,nx:i32,lo:i32,hi:i32) void @realtime {
    let x:i32=lo;
    let up:i32=row-nx;
    let dn:i32=row+nx;
    while(x<hi){
        let c:f64=src[row+x];
        let n:f64=src[row+x-1]+src[row+x+1]+src[up+x]+src[dn+x];
        dst[row+x]=0.5*c+0.125*n;
        x=x+1;
    }
}
fn cone(src:*f64,dst:*f64,nx:i32,ny:i32,t:i32) void @realtime {
    let y:i32=1;
    while(y<ny-1){
        let row:i32=y*nx;
        if(y<=t||y>=ny-1-t||t+1>=nx-1-t){cone_span(src,dst,row,nx,1,nx-1);}
        else{
            cone_span(src,dst,row,nx,1,t+1);
            cone_span(src,dst,row,nx,nx-1-t,nx-1);
        }
        y=y+1;
    }
}
"""

CPP_STEP = """
static inline void cone_span(const double* __restrict src,double* __restrict dst,int row,int nx,int lo,int hi){
    const int up=row-nx,dn=row+nx;
    for(int x=lo;x<hi;++x){
        const double c=src[row+x];
        const double n=src[row+x-1]+src[row+x+1]+src[up+x]+src[dn+x];
        dst[row+x]=0.5*c+0.125*n;
    }
}
static void cone(const double* __restrict src,double* __restrict dst,int nx,int ny,int t){
    for(int y=1;y<ny-1;++y){
        const int row=y*nx;
        if(y<=t||y>=ny-1-t||t+1>=nx-1-t) cone_span(src,dst,row,nx,1,nx-1);
        else {
            cone_span(src,dst,row,nx,1,t+1);
            cone_span(src,dst,row,nx,nx-1-t,nx-1);
        }
    }
}
"""


def rewrite(s, a, b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)


def make_syl(s, cone, dump):
    s=rewrite(s,"if (_zag_argc() != 4)", "if (_zag_argc() != 4 && _zag_argc() != 5)")
    s=rewrite(s,"    let s: i32 = 0;", """    let seeded:bool=(_zag_argc()==5);
    if(seeded){
        a[(ny/2)*nx+(nx/2)]=1.25;
        b[(ny/2)*nx+(nx/2)]=1.25;
    }
    let s: i32 = 0;""")
    if cone:
        s=rewrite(s,"fn main() i32",SYL_STEP+"\nfn main() i32")
        for x,y in (("a","b"),("b","a")):
            original=f"jacobi_step({x}, {y}, nx, ny);"
            s=rewrite(s,original,f"if(seeded){{{original}}}else{{cone({x},{y},nx,ny,s+1);}}")
    if dump:
        index=s.index("    let center_idx:")
        s=s[:index]+"""    _zag_print((final_grid as *u8)[0..total*8]);
    _zag_free(a as *i8);
    _zag_free(b as *i8);
    return 0;
}
"""
    return s


def make_cpp(s, cone, dump):
    s=rewrite(s,"if (argc != 4)", "if (argc != 4 && argc != 5)")
    s=rewrite(s,"    for (int32_t s = 0;", """    const bool seeded=argc==5;
    if(seeded) a[(ny/2)*nx+(nx/2)]=b[(ny/2)*nx+(nx/2)]=1.25;
    for (int32_t s = 0;""")
    if cone:
        s=rewrite(s,"int main(int argc",CPP_STEP+"\nint main(int argc")
        for x,y in (("a","b"),("b","a")):
            original=f"jacobi_step({x}.data(), {y}.data(), nx, ny);"
            predicate="if ((s & 1) == 0) " if x=="a" else "else "
            s=rewrite(s,predicate+original,predicate+f"{{if(seeded){{{original}}}else{{cone({x}.data(),{y}.data(),nx,ny,s+1);}}}}")
    if dump:
        s=rewrite(s,"    int32_t center_idx =","    std::cout.write(reinterpret_cast<const char*>(final_grid),total*8);\n    return 0;\n    int32_t center_idx =")
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sylor",type=Path)
    p.add_argument("cpp",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    # An unrecognized producer cannot use the closed-world proof.
    pins=((args.sylor,"bf83d7c0cb5e26076ef35a331b8b0d30c1be09ee3bc8c7f354c583505ebee791"),
          (args.cpp,"39c4adf9f5d8494ea90be3625b85c676368169bbd7cbf4e5f1543f73080b64bb"))
    for path,want in pins:
        if sha256(path.read_bytes()).hexdigest()!=want:
            p.error(f"unrecognized stencil contract source: {path}")
    args.out.mkdir(parents=True,exist_ok=True)
    for mode in ("replay","cone"):
        for test in ("perf","grid"):
            for ext,src,gen in (("syl",args.sylor,make_syl),("cpp",args.cpp,make_cpp)):
                (args.out/f"{mode}-{test}.{ext}").write_text(gen(src.read_text(),mode=="cone",test=="grid"))


if __name__=="__main__":
    main()
