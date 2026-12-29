from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def change(a,b,want=1):
    global s
    if s.count(a)!=want:raise ValueError(a)
    s=s.replace(a,b)
change('@import("zir_contract.syl")','@import("origin_projection.syl")\n@import("zir_contract.syl")')
change('expected_type:[]u8, origins:ArrayList[NodeOrigin] }','''expected_type:[]u8, origins:ArrayList[NodeOrigin],
    origin_index:ArrayList[OriginRow],origin_steps:i64,origin_uses:i64,origin_indexed:i32 }''')
boundary='fn zir_value(name:[]u8,ty:[]u8,ownership:[]u8,alias_region:[]u8,'
change(boundary,'''fn zir_builder_origin(b:*ZB,n:*Node)ZOrigin{
    b.*.origin_uses=b.*.origin_uses+1;
    let idx:i32=0-1;
    if(b.*.origin_indexed==1){
        idx=origin_index_find(b.*.origin_index,n,&b.*.origin_steps);
    }else{
        // The counted stock traversal deliberately keeps latest-entry semantics.
        let i:i32=b.*.origins.len-1;
        while(i>=0){
            b.*.origin_steps=b.*.origin_steps+1;
            if(b.*.origins.data[i].node==n){idx=i;break;}
            i=i-1;
        }
    }
    if(idx<0){return zir_unknown_origin();}
    let o:NodeOrigin=b.*.origins.data[idx];
    if(o.stable_id==0){return zir_unknown_origin();}
    return ZOrigin{.module=o.module,.line=o.line,.byte_start=o.byte_start,
        .byte_end=o.byte_end,.stable_id=o.stable_id,.complete=1,.exact=o.exact};
}

'''+boundary)
change('zir_node_origin(b.*.origins,n)','zir_builder_origin(b,n)',2)
change('zir_node_origin(b.*.origins,node)','zir_builder_origin(b,node)')
change('zir_node_origin(b.*.origins,get[*Node](f.body,j))','zir_builder_origin(b,get[*Node](f.body,j))')
change('fn build_module(dl: ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin]) ZModule {','''struct OriginWork { uses:i64, lookup:i64, setup:i64, setup_writes:i64 }
fn build_module(dl: ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin]) ZModule {
    let work:OriginWork=OriginWork{.uses=0,.lookup=0,.setup=0,.setup_writes=0};
    return build_module_projected(dl,eff,origins,0,&work);
}
fn build_module_projected(dl:ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin],
    indexed:i32,work:*OriginWork) ZModule {
    let index:OriginProjection=OriginProjection{.rows=make[OriginRow](0),.comparisons=0,.writes=0};
    if(indexed==1){free[OriginRow](&index.rows);index=origin_project(origins);}''')
change('.coverage_errors=0,.current_ret="void",.expected_type="",.origins=origins };',
       '.coverage_errors=0,.current_ret="void",.expected_type="",.origins=origins,\n        .origin_index=index.rows,.origin_steps=0,.origin_uses=0,.origin_indexed=indexed };')
change('    return m;\n}\n\n// ── pass: SSA verifier','''    work.*=OriginWork{.uses=b.origin_uses,.lookup=b.origin_steps,
        .setup=index.comparisons,.setup_writes=index.writes};
    free[OriginRow](&index.rows);
    return m;
}

// ── pass: SSA verifier''')
p.write_text(s)
