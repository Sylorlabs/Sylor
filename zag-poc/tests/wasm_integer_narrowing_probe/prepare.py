from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
target=root/'selfhost/native/wasm.syl'
base=target.read_text()
key='fn wo_cast_to(buf: *ArrayList[u8], src: []u8, dst: []u8) void {'
assert base.count(key)==1
assert hashlib.sha256(base.encode()).hexdigest()=='faf94bf0b231f5c96ce6b06f4ef7dffb40e3cb1db46382b5b38a881d8a1cbe30'
prefix='''// Logical integer aliases only; do not include pointer, aggregate, enum or bool.
fn wc_integer(t:[]u8)i32 {
    return (@strEq(t,"i8")||@strEq(t,"u8")||@strEq(t,"i16")||@strEq(t,"u16")||
        @strEq(t,"i32")||@strEq(t,"u32")||@strEq(t,"i64")||@strEq(t,"u64")) as i32;
}
'''
branch='''
    if(_zag_argc()==4&&@strEq(_zag_arg(3),"fix")&&wc_integer(src)==1&&(@strEq(dst,"i8")||@strEq(dst,"u8")||@strEq(dst,"i32")||@strEq(dst,"u32"))) {
        if(is_i64_ty(src)==1){wb_push(buf,167);} // i32.wrap_i64
        if(@strEq(dst,"i8")){
            wo_i32_const(buf,24);
            wb_push(buf,116); // i32.shl
            wo_i32_const(buf,24);
            wb_push(buf,117); // i32.shr_s
        }else if(@strEq(dst,"u8")){
            wo_i32_const(buf,255);
            wb_push(buf,113); // i32.and
        }
        return;
    }
'''
target.write_text(base.replace(key,prefix+key+branch))
for label,data in [('original',base.encode()),('overlay',target.read_bytes())]:
    print(label,hashlib.sha256(data).hexdigest())
