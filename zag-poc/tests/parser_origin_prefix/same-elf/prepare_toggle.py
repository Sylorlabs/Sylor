#!/usr/bin/env python3
"""Separate same-image marginal-attribution probe, not the production candidate."""
import argparse,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("prefix_candidate",type=Path)
p.add_argument("out",type=Path)
a=p.parse_args()
candidate,out=a.prefix_candidate.resolve(),a.out.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not out.exists() and not out.is_relative_to(candidate)
out.mkdir(parents=True)
approved={
    "trace":("fd1effe5bc372b76408972a9ad5132e58b9e68c1807cf019a698158eb116fb26","13f7146ebd259f4d1b4edbc7cc284a00951b4880efdc64c7eb0e05d8be7e5374"),
    "timed":("543802bfba276cbc7eb1549df41ed1e9917f18930897dbe4cfa103c312eddc0c","edd105e69279e9bd65f50165c8183826aae82da86d7305b9a472ab62b42a0838"),
}
def rep(s,k,v):
    assert s.count(k)==1,k
    return s.replace(k,v)
manifest={}
for mode in ("trace","timed"):
    dst=out/mode
    shutil.copytree(candidate/mode,dst,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready"))
    host=dst/"selfhost"
    parse=host/"parse.syl";main=host/"research_parser_frontend.syl"
    assert (sha(parse),sha(main))==approved[mode],mode
    old="    let origin_id:i64=parser_origin_finish(p.*.origin_id_prefix,span.start,span.end,origin_kind);"
    counters='''global let origin_control_full_marks:i64;
global let origin_control_memo_marks:i64;
''' if mode=="trace" else ""
    pair=('','') if mode=="timed" else (
        "\n        origin_control_memo_marks=origin_control_memo_marks+1;",
        "\n        origin_control_full_marks=origin_control_full_marks+1;")
    q=parse.read_text()
    q=rep(q,old,'''
    let origin_id:i64=0;
    if(origin_control_mode==1){
        origin_id=parser_origin_finish(p.*.origin_id_prefix,span.start,span.end,origin_kind);'''+pair[0]+'''
    }else{
        origin_id=node_origin_stable_id(p.*.origin,span.start,span.end,origin_kind);'''+pair[1]+'''
    }''')
    parse.write_text(q)
    entry=rep(main.read_text(),'@import("parse.syl")','@import("parse.syl")\n\nglobal let origin_control_mode:i32;\n'+counters)
    x=rep(entry,"    if(_zag_argc()!=2){return 1;}","""    // Same argc, argv widths, prefix setup, and image for both paths.
    if(_zag_argc()!=3){return 1;}
    let mode:[]u8=_zag_arg(2);
    let base_ok:i32=@strEq(mode,"base") as i32;
    let memo_ok:i32=@strEq(mode,"memo") as i32;
    if(base_ok==0&&memo_ok==0){return 3;}
    origin_control_mode=memo_ok;""")
    if mode=="trace":
        x=rep(x,'    return 0;\n}', '''    let old_count:[]u8=_zag_i64_to_str(origin_control_full_marks);
    let new_count:[]u8=_zag_i64_to_str(origin_control_memo_marks);
    _zag_eprintln(_zag_str_concat("PREFIX_COUNTS|",_zag_str_concat(old_count,_zag_str_concat("|",new_count))));
    return 0;
}''')
    main.write_text(x)
    manifest[mode]={"parse_sha256":sha(parse),"entry_sha256":sha(main)}
(out/"source-pins.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps(manifest,indent=2))
