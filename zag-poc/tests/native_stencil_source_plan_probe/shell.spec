@import("../std/rt.syl")

fn get_u16(bytes:[]u8,i:i32)u16 {
    return ((bytes[2*i] as i32)+256*(bytes[2*i+1] as i32)) as u16;
}
fn emit(v:i32)void {
    let s:[]u8=_zag_i64_to_str(v as i64);
    _zag_println(s);
    _zag_str_free(s);
}
fn readarg(i:i32)i32 {
    return _zag_str_to_i64(_zag_arg(i)) as i32;
}
fn update(src:*i64,dst:*i64,n:i32)void {
    let y:i32=1;
    while(y<=n-2) {
        let x:i32=1;
        while(x<=n-2) {
            let i:i32=y*n+x;
            let s:i32=NUMERATOR_HOLE;
            dst[i]=(s/DIVISOR_HOLE) as i64;
            x=x+1;
        }
        y=y+1;
    }
}

fn main()i32 {
    if(_zag_argc()!=6){return 2;}
    let n:i32=readarg(1);let steps:i32=readarg(2);
    let xq:i32=readarg(4);let yq:i32=readarg(5);
    if(n<3||n>512||steps<0||steps>24||xq<0||yq<0||xq>=n||yq>=n){return 2;}
    let input:[]u8=_zag_read_file(_zag_arg(3));
    if(input.len!=2*n*n){return 2;}
    let bytes:i32=8*n*n;
    let p:*i64=_zag_malloc(bytes) as *i64;
    if(p==null as *i64){return 5;}
    let q:*i64=_zag_malloc(bytes) as *i64;
    if(q==null as *i64){_zag_free(p as *i8);return 5;}
    let y:i32=0;
    while(y<n) {
        let x:i32=0;
        while(x<n) {
            let i:i32=y*n+x;
            if(x==0||y==0||x==n-1||y==n-1){p[i]=0;q[i]=0;}
            else{p[i]=get_u16(input,i) as i64;}
            x=x+1;
        }
        y=y+1;
    }
    let t:i32=0;
    while(t<steps) {
        update(p,q,n);
        let tmp:*i64=p;p=q;q=tmp;t=t+1;
    }
    emit(p[yq*n+xq] as i32);
    _zag_free(p as *i8);_zag_free(q as *i8);
    _zag_free(_zag_slice_ptr(input));
    return 0;
}
