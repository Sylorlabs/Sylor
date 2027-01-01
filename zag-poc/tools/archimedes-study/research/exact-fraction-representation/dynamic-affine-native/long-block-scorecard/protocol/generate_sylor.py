"""Preserve the reviewed exact and approximate kernel source bytes."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);work=Path(sys.argv[2]);work.mkdir(exist_ok=True)
for mode in ('exact','f32','f64'):
    old=(root/f'{mode}.syl').read_text();prefix=old[:old.index('fn main()')]
    tail='''
fn main()i32 {
    let argc:i32=_zag_argc();
    if(argc!=4 && argc!=5){return 1;}
    let check:bool=@strEq(_zag_arg(2),"verify");
    let clock_only:bool=@strEq(_zag_arg(2),"clock");
    let timed:bool=@strEq(_zag_arg(2),"bench");
    if(!check && !clock_only && !timed){return 1;}
    if(check && argc!=5){return 1;}
    if(!check && argc!=4){return 1;}
    let begin:i64=ns();
    let seed:i64=_zag_str_to_i64(_zag_arg(3));
    if(seed!=123456789 || begin<0){return 2;}
    if(clock_only){
        let i:i32=0;let bits:i64=0;
        let before:i64=ns();
        while(i<10000){let now:i64=ns();if(now<0){return 3;}bits=bits+(now&1);i=i+1;}
        let after:i64=ns();if(before<0 || after<before){return 3;}
        print_i64(after-before);print_i64(10000);print_i64(bits);
        return 0;
    }
    let requested:i32=0;
    if(check){requested=_zag_str_to_i64(_zag_arg(4)) as i32;if(requested<0 || requested>=256){return 2;}}
    let input:[]u8=_zag_read_file(_zag_arg(1));
    if(input.len!=3145728){_zag_free(_zag_slice_ptr(input));return 2;}
    let count:i32=262144;
    unsafe {
        let ptr:*i32=_zag_slice_ptr(input) as *i32;
        let weighted:i64=0;let weighted_abs:i64=0;let p:i32=0;
        let setup_end:i64=ns();
        if(setup_end<begin){_zag_free(_zag_slice_ptr(input));return 3;}
        if(check) {
            let mask:u32=(seed as u32)^((((requested as i64)+1)*1103515245) as u32);
            let rotation:i32=((seed+(requested as i64)*8191)%262144) as i32;
            let i:i32=rotation;
            while(i<count){let a:i32=ptr[i*3];let b:i32=ptr[i*3+1];let c:i32=((ptr[i*3+2] as u32)^mask) as i32;let v:i64=kernel(a,b,c);print_i64(v);i=i+1;}
            i=0;
            while(i<rotation){let a:i32=ptr[i*3];let b:i32=ptr[i*3+1];let c:i32=((ptr[i*3+2] as u32)^mask) as i32;let v:i64=kernel(a,b,c);print_i64(v);i=i+1;}
            _zag_free(_zag_slice_ptr(input));return 0;
        }
        let start:i64=ns();if(start<0){_zag_free(_zag_slice_ptr(input));return 4;}
        while(p<256){
            let mask:u32=(seed as u32)^((((p as i64)+1)*1103515245) as u32);
            let rotation:i32=((seed+(p as i64)*8191)%262144) as i32;
            let sum:i64=0;let absolute:i64=0;
            let i:i32=rotation;
            while(i<count){
                let a:i32=ptr[i*3];let b:i32=ptr[i*3+1];let c:i32=((ptr[i*3+2] as u32)^mask) as i32;
                let v:i64=kernel(a,b,c);sum=sum+v;
                if(v<0){absolute=absolute-v;}else{absolute=absolute+v;}
                i=i+1;
            }
            i=0;
            while(i<rotation){
                let a:i32=ptr[i*3];let b:i32=ptr[i*3+1];let c:i32=((ptr[i*3+2] as u32)^mask) as i32;
                let v:i64=kernel(a,b,c);sum=sum+v;
                if(v<0){absolute=absolute-v;}else{absolute=absolute+v;}
                i=i+1;
            }
            weighted=weighted+((p as i64)+1)*sum;weighted_abs=weighted_abs+((p as i64)+1)*absolute;
            p=p+1;
        }
        let end:i64=ns();
        if(end<start){_zag_free(_zag_slice_ptr(input));return 5;}
        print_i64(setup_end-begin);print_i64(end-start);print_i64(weighted);print_i64(weighted_abs);
        _zag_free(_zag_slice_ptr(input));return 0;
    }
}
'''
    (work/f'{mode}.syl').write_text(prefix+tail)
