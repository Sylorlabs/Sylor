from pathlib import Path
s=Path('snapshot/selfhost/native')
cg=(s/'ncodegen.syl').read_text()
stub=cg[cg.index('struct GlobalSym '):cg.index('// User globals occupy')]
env=(s/'ncodegen_env.syl').read_text()
env=env[env.index('struct Env '):]
layout=(s/'ncodegen_layout.syl').read_text()
layout=layout[layout.index('fn cg_find_struct('):layout.index('// Field index of')]
observer=cg[cg.index('fn cg_zf_formal('):cg.index('fn cg_expr_type(n:')]
mark=cg[cg.index('        if(env.zformals.cap>0){',cg.index('let pdisp: i32 = 0;',cg.index('fn cg_lower_fn('))):cg.index('        if (i + param_shift < 6) {',cg.index('fn cg_lower_fn('))]
obs_src=r'''
fn put_num(x:i32)void{let s:[]u8=_zag_i64_to_str(x as i64);_zag_println(s);_zag_str_free(s);}
fn flags(cg:*Cg,env:*Env,n:*Node,f:Field,base:[]u8,d:*Node,fi:i32,raw:[]u8,legacy:[]u8)i32{
    let p:*ZfFact=&cg.*.zf.*.facts.data[0];
    let acc:i32=0;
    if(cg.*.zowner==p.*.owner){acc=acc+1;}
    if(f.base==p.*.base_node){acc=acc+2;}
    if(p.*.decl==d){acc=acc+4;}
    if(fi==p.*.field_i){acc=acc+8;}
    switch(f.base.*){.id=>|id|{
        if(@strEq(p.*.formal_name,id.name)){acc=acc+16;}
        if(cg_zf_formal(env,id.name,base)==p.*.formal_i){acc=acc+512;}
    }else=>{}}
    if(@strEq(base,p.*.struct_name)){acc=acc+32;}
    if(@strEq(f.fname,p.*.field_name)){acc=acc+64;}
    if(@strEq(raw,p.*.raw)){acc=acc+128;}
    if(@strEq(legacy,p.*.raw)){acc=acc+256;}
    return acc;
}
fn main() i32{
    let decls:ArrayList[*Node]=parse_program("struct Pair {lo:i32,hi:i64} fn high(x:Pair)i64{return x.hi;}");
    let owner:*Node=decls.data[1];
    let sd:StructDecl=StructDecl{.name="",.fields=make[Param](1),.tparams=make[[]u8](1),.origin="<root>"};
    let shadow:ZfShadow=ZfShadow{.facts=make[ZfFact](32),.offered=0,.dropped=0,.ordinary=0,.unmatched=0};
    let cg:Cg=Cg{.decls=decls,.zf=&shadow,.zowner=owner};
    let env:Env=cg_env_new(0);
    if(cg.zf!=null as *ZfShadow){env.zformals=make[i32](8);}
    switch(owner.*){.fn_decl=>|fn_meta|{
        let i:i32=0;
        let p:Param=fn_meta.params.data[i];
        let pt:[]u8=p.pty;
        let disp:i32=cg_slot_alloc_br(&env,p.name,pt,1,1);
        MARK
        let statement:*Node=fn_meta.body.data[0];
        switch(statement.*){.ret=>|r|{
            let n:*Node=r.expr;
            switch(n.*){.fld=>|f|{
                let winner:*Node=null as *Node;
                let wp:**Node=null as **Node;
                if(cg.zf!=null as *ZfShadow){wp=&winner;}
                let hit:i32=cg_find_struct_zf(&cg,pt,&sd,wp);
                if(hit==0){return 3;}
                let raw:[]u8=sd.fields.data[1].pty;
                let legacy:[]u8=cg_norm_type(raw);
                push[ZfFact](&shadow.facts,ZfFact{.owner=owner,.site=n,.base_node=f.base,.decl=decls.data[0],.formal_i=0,
                                  .field_i=1,.formal_name="x",.owner_name="high",.struct_name="Pair",
                                  .field_name="hi",.raw="i64",.origin=0,.exact=0,.visited=0,.agree=0,.refused=0});
                put_num(env.zformals.len);
                put_num(env.zformals.data[0]);
                put_num(cg_zf_formal(&env,p.name,pt));
                put_num((winner==decls.data[0]) as i32);
                put_num(flags(&cg,&env,n,f,pt,winner,1,raw,legacy));
                cg_zf_observe(&cg,&env,n,f,pt,winner,1,raw,legacy);
                put_num(shadow.facts.data[0].visited);
                put_num(shadow.facts.data[0].agree);
                put_num(shadow.facts.data[0].refused);
                return 0;
            }else=>{}}
        }else=>{}}
    }else=>{}}
    return 2;
}
'''
p=s/'research_field_minimal.syl'
p.write_text('@import("ncodegen_types.syl")\n@import("../zir_contract.syl")\n'+stub+env+layout+observer+obs_src.replace('MARK',mark))
