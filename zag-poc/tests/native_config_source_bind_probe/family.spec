@import("../std/config_flat.syl")
@import("../std/list.syl")

fn cfg_number(n:i64)void {
    let s:[]u8=_zag_i64_to_str(n);
    _zag_print(s);
    _zag_print("|");
    _zag_str_free(s);
}
fn cfg_send(r:ConfigFlatParseResult, v:ConfigFlatValue)void {
    cfg_number(r.ok as i64);
    cfg_number(r.code);
    cfg_number(r.count as i64);
    cfg_number(r.error_line as i64);
    cfg_number(v.found as i64);
    cfg_number(v.value.len as i64);
    _zag_print(v.value);
    _zag_println("");
}
fn cfg_closed(input:[]u8, query:[]u8, cap:i32)void {
    let entries:ArrayList[ConfigFlatEntry]=make[ConfigFlatEntry](128);
    let r:ConfigFlatParseResult=config_flat_parse_bounded(input,entries.data,cap);
    let v:ConfigFlatValue=ConfigFlatValue{.found=0,.value=""};
    if(r.ok==1) { v=config_flat_find(entries.data,r.count,query); }
    cfg_send(r,v);
    free[ConfigFlatEntry](&entries);
}

fn main()i32 {
    if(_zag_argc()!=4){return 2;}
    let input:[]u8=_zag_read_file(_zag_arg(1));
    if(input.len<0){return 2;}
    let query:[]u8=_zag_arg(2);
    let cap:i32=_zag_str_to_i64(_zag_arg(3)) as i32;
    cfg_closed(input,query,cap);
    _zag_free(_zag_slice_ptr(input));
    return 0;
}
