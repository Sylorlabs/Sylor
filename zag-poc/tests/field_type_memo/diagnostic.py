from pathlib import Path
import argparse
p=argparse.ArgumentParser()
p.add_argument('snapshot',type=Path)
a=p.parse_args()
d=a.snapshot/'selfhost/native'
cg=(d/'ncodegen.syl').read_text()
env=(d/'ncodegen_env.syl').read_text()
cfg=cg[cg.index('struct GlobalSym '):cg.index('// User globals occupy')]
env=env[env.index('struct Env '):]
core=cg[cg.index('fn cg_fm_index('):cg.index('fn cg_expr_type(n:')]
probe=r'''
fn ok(n:i32)void{let s:[]u8=_zag_i64_to_str(n as i64);_zag_println(s);_zag_str_free(s);}
fn main() i32{
    let ds:ArrayList[*Node]=parse_program("struct Pair {lo:i32,hi:i64} fn high(x:Pair)i64{return x.hi;} fn second(x:Pair)i64{return x.hi;}");
    let owner:*Node=ds.data[1];
    let formal:*Node=mk_ident("x");
    let n:*Node=mk_field(formal,"hi");
    let f:Field=Field{.base=formal,.fname="hi"};
    let sd:StructDecl=switch(ds.data[0].*){.struct_=>|z|z,else=>StructDecl{.name=""}};
    let m:FmMemo=FmMemo{.decl_data=ds.data as i64,.decl_count=ds.len};
    let count:FmCounts=FmCounts{.field_queries=0,.legacy_scans=0,.hits=0,.fills=0,.replacements=0,.stale=0};
    let cg:Cg=Cg{.decls=ds,.fm=&m,.fm_owner=owner,.fmcount=&count};
    let env:Env=cg_env_new(0);
    let disp:i32=cg_slot_alloc_br(&env,"x","Pair",1,1);
    env.fm_gen=1;env.fm_bits=1;
    if(cg_fm_get(&cg,&env,n,formal).len!=0){return 10;}
    cg_fm_put(&cg,&env,n,f,"Pair",sd,"i64","i64");
    if(m.rows.cap!=512 || m.occupancy.len!=16){return 11;}
    if(!@strEq(cg_fm_get(&cg,&env,n,formal),"i64")){return 12;}
    if(cg_fm_get(&cg,&env,n,mk_ident("x")).len!=0){return 13;}
    cg.fm_owner=ds.data[2];
    if(cg_fm_get(&cg,&env,n,formal).len!=0){return 14;}
    cg.fm_owner=owner;
    m.decl_count=m.decl_count+1;
    if(cg_fm_get(&cg,&env,n,formal).len!=0){return 15;}
    m.decl_count=ds.len;
    let scope:CgScopeMark=cg_scope_begin(&env);
    let _shadow:i32=cg_slot_alloc_typed(&env,"x","Pair",1);
    if(cg_fm_get(&cg,&env,n,formal).len!=0){return 16;}
    let first:i64=count.fills;
    cg_fm_put(&cg,&env,n,f,"Pair",sd,"i64","i64");
    if(count.fills!=first){return 17;}
    cg_scope_end(&env,scope);
    if(cg_fm_get(&cg,&env,n,formal).len!=0){return 18;}
    cg_fm_put(&cg,&env,n,f,"Pair",sd,"i64","i64");
    if(!@strEq(cg_fm_get(&cg,&env,n,formal),"i64")){return 19;}
    cg_slot_rebind(&env,"x",disp,"Pair",1);
    if(env.fm_bits!=0||cg_fm_get(&cg,&env,n,formal).len!=0){return 20;}
    let nfill:i64=count.fills;
    cg_fm_put(&cg,&env,n,f,"Pair",sd,"i64","i64");
    if(count.fills!=nfill){return 21;}

    let other_env:Env=cg_env_new(0);
    let _d2:i32=cg_slot_alloc_br(&other_env,"x","Pair",1,1);
    other_env.fm_gen=1;other_env.fm_bits=1;
    let all:ArrayList[*Node]=make[*Node](512);
    let i:i32=0;
    while(i<512){push[*Node](&all,null as *Node);i=i+1;}
    let l:*Node=null as *Node;
    let r:*Node=null as *Node;
    i=0;
    while(i<=512&&r==null as *Node){
        let v:*Node=mk_field(formal,"hi");
        let ix:i32=cg_fm_index(v);
        if(all.data[ix]==null as *Node){all.data[ix]=v;}
        else{l=all.data[ix];r=v;}
        i=i+1;
    }
    if(l==null as *Node||r==null as *Node||l==r||cg_fm_index(l)!=cg_fm_index(r)){return 22;}
    cg_fm_put(&cg,&other_env,l,f,"Pair",sd,"i64","i64");
    if(!@strEq(cg_fm_get(&cg,&other_env,l,formal),"i64")){return 23;}
    let before:i64=count.replacements;
    cg_fm_put(&cg,&other_env,r,f,"Pair",sd,"i64","i64");
    if(count.replacements!=before+1||cg_fm_get(&cg,&other_env,l,formal).len!=0||
        !@strEq(cg_fm_get(&cg,&other_env,r,formal),"i64")){return 24;}
    ok(count.hits as i32);
    ok(count.fills as i32);
    ok(count.stale as i32);
    return 0;
}
'''
(d/'research_field_memo_diagnostic.syl').write_text('@import("ncodegen_types.syl")\n'+cfg+env+core+probe)
