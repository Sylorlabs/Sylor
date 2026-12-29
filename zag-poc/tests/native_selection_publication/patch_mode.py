"""Fail before rename if umask removed required owner bits of the new ELF."""
from pathlib import Path
import sys

path=Path(sys.argv[1])
s=path.read_text()
begin=s.index("fn znc_write_new_staging_mode(")
end=s.index("\n}",begin)+2
part=s[begin:end]
anchor="    let off:i32=0;let ok:i32=1;"
assert part.count(anchor)==1
part=part.replace(anchor,"""    // Respect the caller's umask. Never publish a successful ELF if the
    // actual new inode has lost the owner's read or execute permission.
    if(mode==448){
        let meta:ArrayList[u8]=make[u8](144);meta.len=144;
        let got:i64=_zag_raw_syscall(5,fd,_zag_slice_ptr(meta.data[0..meta.len]) as i64,0,0,0,0);
        let required:i64=320;
        let actual:i64=0;
        if(got==0){actual=fc_u32_at(meta.data[0..meta.len],24);}
        free[u8](&meta);
        if(got!=0||(actual&required)!=required){
            let _close_bad:i64=_zag_raw_syscall(3,fd,0,0,0,0,0);
            let _remove_bad:i32=fc_unlink(path);return 0;
        }
    }
""" + anchor)
path.write_text(s[:begin]+part+s[end:])
