import argparse, pathlib, shutil, subprocess
P=pathlib.Path
p=argparse.ArgumentParser()
p.add_argument('root',type=P);p.add_argument('out',type=P);p.add_argument('driver_source',type=P)
a=p.parse_args();root,out=a.root.resolve(),a.out.resolve()
git=lambda *xs:subprocess.check_output(['git','-C',root,*xs],text=True).strip()
assert git('rev-parse','HEAD')=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not git('status','--porcelain','--untracked-files=no')
top=P(git('rev-parse','--show-toplevel'))
assert not out.is_relative_to(top) and not top.is_relative_to(out)
assert not out.exists()
out.mkdir(parents=True)
for d in ('selfhost','std'):
    shutil.copytree(root/d,out/d,ignore=shutil.ignore_patterns('.zag-cache','.zagd.semantic-ready','.zagd'))
shutil.copy2(root/'sylor.mod',out)
def edit(path,fn):
    f=out/'selfhost'/path; f.write_text(fn(f.read_text()))
def rep(s,x,y,count=1):
    assert s.count(x)==count,(x,s.count(x),count)
    return s.replace(x,y)
def contract(s):
    return s+'''
// Research only. Borrowed identity within one parse/build/lower invocation.
struct ZfFact {
    owner:*Node, site:*Node, base_node:*Node, decl:*Node, formal_i:i32,
    field_i:i32, formal_name:[]u8, owner_name:[]u8, struct_name:[]u8,
    field_name:[]u8, raw:[]u8, origin:i64, exact:i32,
    visited:i32, agree:i32, refused:i32
}
struct ZfShadow { facts:ArrayList[ZfFact], offered:i32, dropped:i32, ordinary:i32, unmatched:i32 }
struct ZfWinner { decl:*Node, ordinal:i32 }
fn zf_scalar_raw(t:[]u8)i32 {
    return (@strEq(t,"i8")||@strEq(t,"u8")||@strEq(t,"i16")||@strEq(t,"u16")||
        @strEq(t,"i32")||@strEq(t,"u32")||@strEq(t,"i64")||@strEq(t,"u64")||
        @strEq(t,"f32")||@strEq(t,"f64")||@strEq(t,"bool")) as i32;
}
'''
edit('zir_contract.syl',contract)
def zir(s):
    s=rep(s,'current_ret:[]u8, expected_type:[]u8, origins:ArrayList[NodeOrigin] }',
      'current_ret:[]u8, expected_type:[]u8, origins:ArrayList[NodeOrigin], zf:*ZfShadow, zowner:*Node }')
    s=rep(s,'struct ZBind { name: []u8, val: ZVal, is_alloca: i32, initialized: i32 }',
         'struct ZBind { name: []u8, val: ZVal, is_alloca: i32, initialized: i32, zformal:i32 }')
    s=rep(s,'fn zir_struct_field_type(dl:ArrayList[*Node],ty:[]u8,name:[]u8)[]u8{',
         'fn zir_struct_field_type(dl:ArrayList[*Node],ty:[]u8,name:[]u8,w:*ZfWinner)[]u8{')
    s=rep(s,'if(@strEq(field.name,name)){return field.pty;}',
      'if(@strEq(field.name,name)){if(w!=null as *ZfWinner){w.*.decl=dl.data[i];w.*.ordinal=fi;}return field.pty;}')
    key='fn zir_index_type(ty:[]u8)[]u8{'
    s=rep(s,key,'''
fn zf_record(b:*ZB,n:*Node,f:Field,env:*ArrayList[ZBind],ty:[]u8,raw:[]u8,w:ZfWinner,own:ZOrigin)void{
    if(b.*.zf==null as *ZfShadow||w.decl==null as *Node||zf_scalar_raw(raw)==0){return;}
    if(b.*.zowner==null as *Node){return;}
    switch(b.*.zowner.*){
        .fn_decl=>|owner|{
            if(owner.tparams.len!=0||owner.cap_names.len!=0||owner.is_extern!=0){return;}
            switch(f.base.*){
                .id=>|id|{
                    let bind:ZBind=env_find(env.*,id.name);
                    if(bind.zformal<=0||bind.is_alloca!=0||bind.zformal>owner.params.len){return;}
                    let p:Param=owner.params.data[bind.zformal-1];
                    if(!@strEq(p.name,id.name)||!@strEq(p.pty,ty)||!@strEq(bind.val.ty,ty)){return;}
                    switch(w.decl.*){
                        .struct_=>|d|{
                            if(d.tparams.len!=0||d.repr_c!=0||d.annots.len!=0||!@strEq(d.name,ty)){return;}
                            if(w.ordinal<0||w.ordinal>=d.fields.len){return;}
                            let member:Param=d.fields.data[w.ordinal];
                            if(!@strEq(member.pty,raw)||!@strEq(member.name,f.fname)){return;}
                            b.*.zf.*.offered=b.*.zf.*.offered+1;
                            if(b.*.zf.*.facts.len>=1024){b.*.zf.*.dropped=b.*.zf.*.dropped+1;return;}
                            push[ZfFact](&b.*.zf.*.facts,ZfFact{.owner=b.*.zowner,.site=n,
                                .base_node=f.base,.decl=w.decl,.formal_i=bind.zformal-1,
                                .field_i=w.ordinal,.formal_name=id.name,.owner_name=owner.name,
                                .struct_name=d.name,.field_name=f.fname,.raw=raw,
                                .origin=own.stable_id,.exact=own.exact,.visited=0,.agree=0,.refused=0});
                        }
                        else=>{}
                    }
                }
                else=>{}
            }
        }
        else=>{}
    }
}
''' +key)
    s=rep(s,'let base:ZVal=lower_expr(b,blk,f.base,env,dl);let ty:[]u8=zir_struct_field_type(dl,base.ty,f.fname);',
      '''let base:ZVal=lower_expr(b,blk,f.base,env,dl);
            let w:ZfWinner=ZfWinner{.decl=null as *Node,.ordinal=0-1};
            let wp:*ZfWinner=null as *ZfWinner;
            if(b.*.zf!=null as *ZfShadow){wp=&w;}
            let ty:[]u8=zir_struct_field_type(dl,base.ty,f.fname,wp);
            zf_record(b,n,f,env,base.ty,ty,w,own);''')
    s=rep(s,'    let function_origin:ZOrigin=b.*.origin;', '    b.*.zowner=node;\n    let function_origin:ZOrigin=b.*.origin;')
    s=rep(s,'.is_alloca = 0,.initialized=1 });\n        i = i + 1;\n    }\n    let blk:',
           '.is_alloca = 0,.initialized=1,.zformal=i+1 });\n        i = i + 1;\n    }\n    let blk:')
    s=rep(s,'fn build_module(dl: ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin]) ZModule {',
      '''fn build_module(dl: ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin]) ZModule {
    return build_module_zf(dl,eff,origins,null as *ZfShadow);
}
fn build_module_zf(dl:ArrayList[*Node],eff:map.StringMap[i32],origins:ArrayList[NodeOrigin],zf:*ZfShadow)ZModule{''')
    s=rep(s,'.coverage_errors=0,.current_ret="void",.expected_type="",.origins=origins };',
         '.coverage_errors=0,.current_ret="void",.expected_type="",.origins=origins,.zf=zf,.zowner=null as *Node };')
    return s
edit('zir.syl',zir)
def layout(s):
    s=rep(s,'fn cg_find_struct(cg: *Cg, sname: []u8, out: *StructDecl) i32 {',
      '''fn cg_find_struct(cg:*Cg,sname:[]u8,out:*StructDecl)i32{
    return cg_find_struct_zf(cg,sname,out,null as **Node);
}
fn cg_find_struct_zf(cg:*Cg,sname:[]u8,out:*StructDecl,found:**Node)i32{''')
    return rep(s,'if (@strEq(s.name, sname)) { out.* = s; return 1; }',
                 'if (@strEq(s.name, sname)) { out.* = s; if(found!=null as **Node){found.*=d;} return 1; }')
edit('native/ncodegen_layout.syl',layout)
def env(s):
    s=rep(s,'    count:       i32,','    zformals:    ArrayList[i32], // shadow-only, parallel to live env entries\n    count:       i32,')
    s=rep(s,'    free[i32](&env.*.byref);','    free[i32](&env.*.byref);\n    if(env.*.zformals.cap>0){free[i32](&env.*.zformals);}')
    s=rep(s,'        let _b: i32 = pop[i32](&env.*.byref);','        let _b: i32 = pop[i32](&env.*.byref);\n        if(env.*.zformals.cap>0){let _z:i32=pop[i32](&env.*.zformals);}')
    s=rep(s,'            set[i32](&env.*.byref, i, byref);','            set[i32](&env.*.byref, i, byref);\n            if(env.*.zformals.cap>0){env.*.zformals.data[i]=0;}',2)
    return rep(s,'    push[i32](&env.*.byref, byref);','    push[i32](&env.*.byref, byref);\n    if(env.*.zformals.cap>0){push[i32](&env.*.zformals,0);}',2)
edit('native/ncodegen_env.syl',env)
def native(s):
    s=rep(s,'    cur_fn:      []u8,','    zf:*ZfShadow,\n    zowner:*Node,\n    cur_fn:      []u8,')
    key='fn cg_expr_type(n: *Node, env: *Env, syms: ArrayList[FnSym], cg: *Cg) []u8 {'
    s=rep(s,key,'''
fn cg_zf_formal(env:*Env,name:[]u8,base:[]u8)i32{
    if(env.*.zformals.cap==0){return 0-1;}
    let j:i32=env.*.names.len-1;
    while(j>=0){
        if(@strEq(env.*.names.data[j],name)){
            if(env.*.zformals.data[j]>0&&env.*.byref.data[j]==1&&@strEq(env.*.types.data[j],base)){
                return env.*.zformals.data[j]-1;
            }
            return 0-1;
        }
        j=j-1;
    }
    return 0-1;
}
fn cg_zf_observe(cg:*Cg,env:*Env,n:*Node,f:Field,base:[]u8,d:*Node,fi:i32,raw:[]u8,legacy:[]u8)void{
    if(cg.*.zf==null as *ZfShadow){return;}
    cg.*.zf.*.ordinary=cg.*.zf.*.ordinary+1;
    let ix:i32=0;
    while(ix<cg.*.zf.*.facts.len){
        let p:*ZfFact=&cg.*.zf.*.facts.data[ix];
        if(p.*.site==n){
            p.*.visited=p.*.visited+1;
            let ok:i32=0;
            switch(f.base.*){
                .id=>|id|{
                    if(cg.*.zowner==p.*.owner&&f.base==p.*.base_node&&p.*.decl==d&&fi==p.*.field_i&&
                       @strEq(p.*.formal_name,id.name)&&@strEq(base,p.*.struct_name)&&
                       @strEq(f.fname,p.*.field_name)&&@strEq(raw,p.*.raw)&&@strEq(legacy,p.*.raw)&&
                       cg_zf_formal(env,id.name,base)==p.*.formal_i){
                        ok=1;
                    }
                }
                else=>{}
            }
            if(ok==1){p.*.agree=p.*.agree+1;}else{p.*.refused=p.*.refused+1;}
            return;
        }
        ix=ix+1;
    }
    cg.*.zf.*.unmatched=cg.*.zf.*.unmatched+1;
}
''' +key)
    old='''            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };
            if (cg_find_struct(cg, sname, &sd) == 1) {
                let i: i32 = 0;
                while (i < len[Param](sd.fields)) {
                    if (@strEq(get[Param](sd.fields, i).name, f.fname)) {
                        return cg_norm_type(get[Param](sd.fields, i).pty);
                    }
                    i = i + 1;
                }
            }
            return "";'''
    new='''            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };
            let winner:*Node=null as *Node;
            let wp:**Node=null as **Node;
            if(cg.*.zf!=null as *ZfShadow){wp=&winner;}
            if (cg_find_struct_zf(cg, sname, &sd, wp) == 1) {
                let i: i32 = 0;
                while (i < len[Param](sd.fields)) {
                    if (@strEq(get[Param](sd.fields, i).name, f.fname)) {
                        let raw:[]u8=get[Param](sd.fields, i).pty;
                        let legacy:[]u8=cg_norm_type(raw);
                        cg_zf_observe(cg,env,n,f,bt2,winner,i,raw,legacy);
                        return legacy;
                    }
                    i = i + 1;
                }
            }
            cg_zf_observe(cg,env,n,f,bt2,winner,0-1,"","");
            return "";'''
    s=rep(s,old,new)
    s=rep(s,'    let env: Env = cg_env_new(epilogue);','    let env: Env = cg_env_new(epilogue);\n    if(cg.*.zf!=null as *ZfShadow){env.zformals=make[i32](8);}')
    s=rep(s,'        if (i + param_shift < 6) {','''        if(env.zformals.cap>0){
            let zi:i32=env.names.len-1;
            while(zi>=0){
                if(@strEq(env.names.data[zi],p.name)){env.zformals.data[zi]=i+1;zi=0-1;}
                else{zi=zi-1;}
            }
        }
        if (i + param_shift < 6) {''')
    key='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
    s=rep(s,key,key+'''
    return lower_program_mode_cpu_zf(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,
        allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,null as *ZfShadow);
}
fn lower_program_mode_cpu_zf(decls0in:ArrayList[*Node],errout:*i32,dataout:*ArrayList[u8],
    dynamic_mode:i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,
    sanitize_memory:i32,v2_edition:i32,object_mode:i32,zf:*ZfShadow)ArrayList[Instr]{''')
    s=rep(s,'        .cur_fn = "",','        .zf=zf,.zowner=null as *Node,\n        .cur_fn = "",')
    s=rep(s,'                        cg_lower_fn(&out, f, lbl, syms, &cg);','                        cg.zowner=d2;\n                        cg_lower_fn(&out, f, lbl, syms, &cg);')
    return s
edit('native/ncodegen.syl',native)
driver=a.driver_source.read_text()
helper='''
fn zf_count_line(p:[]u8,v:i64)[]u8{return _zag_str_concat(p,_zag_i64_to_str(v));}
fn zf_write_trace(s:*ZfShadow)void{
    let k:i32=0;
    while(k<s.*.facts.len){
        let f:ZfFact=s.*.facts.data[k];
        let msg:[]u8=zf_count_line("FIELD|",k as i64);
        msg=_zag_str_concat(msg,_zag_str_concat("|",f.owner_name));
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.formal_i as i64);
        msg=_zag_str_concat(msg,_zag_str_concat("|",f.formal_name));
        msg=_zag_str_concat(msg,_zag_str_concat("|",f.struct_name));
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.field_i as i64);
        msg=_zag_str_concat(msg,_zag_str_concat("|",f.field_name));
        msg=_zag_str_concat(msg,_zag_str_concat("|",f.raw));
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.origin);
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.exact as i64);
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.visited as i64);
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.agree as i64);
        msg=zf_count_line(_zag_str_concat(msg,"|"),f.refused as i64);
        _zag_eprintln(msg);
        k=k+1;
    }
    let l:[]u8=zf_count_line("FIELD_TOTAL|",s.*.offered as i64);
    l=zf_count_line(_zag_str_concat(l,"|"),s.*.dropped as i64);
    l=zf_count_line(_zag_str_concat(l,"|"),s.*.ordinary as i64);
    l=zf_count_line(_zag_str_concat(l,"|"),s.*.unmatched as i64);
    _zag_eprintln(l);
}
'''
driver=rep(driver,'fn main() i32 {',helper+'\nfn main() i32 {')
driver=rep(driver,'    let auth:ZirAuthority=zir_prepare_production_with_origins(decls,effects,unit.origins);',
'''    let shadow:ZfShadow=ZfShadow{.facts=make[ZfFact](32),.offered=0,.dropped=0,.ordinary=0,.unmatched=0};
    let built:ZModule=build_module_zf(decls,effects,unit.origins,&shadow);
    let auth:ZirAuthority=zir_select_foreground_transform(built,decls,zir_no_transform_proposal(built));''')
driver=rep(driver,'''    let raw:ArrayList[Instr]=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
        cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);''',
'''    let raw:ArrayList[Instr]=make[Instr](1);
    if(zir_native_subset_supported(auth)==1){
        raw=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);
    }else{
        raw=lower_program_mode_cpu_zf(auth.ast_bridge,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&shadow);
    }
    zf_write_trace(&shadow);
    free[ZfFact](&shadow.facts);''')
(out/'selfhost/native/research_field_shadow.syl').write_text(driver)
