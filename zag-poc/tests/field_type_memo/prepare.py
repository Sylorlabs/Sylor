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
def env(s):
    s=rep(s,'    count:       i32,','    fm_gen:i64,\n    fm_bits:i64,\n    count:       i32,')
    s=rep(s,'        .count = 0,','        .fm_gen=0,.fm_bits=0,\n        .count = 0,')
    k='fn cg_scope_end(env: *Env, mark: CgScopeMark) void {'
    s=rep(s,k,'''// The epoch pins visibility across all binding changes, not run-time values.
fn cg_fm_bump(env:*Env)void {
    if(env.*.fm_gen>=2147483647){env.*.fm_gen=0;env.*.fm_bits=0;return;}
    env.*.fm_gen=env.*.fm_gen+1;
}
''' + k + '''
    if(env.*.fm_gen>0 && env.*.names.len>mark.count){
        cg_fm_bump(env);
        if(mark.count<32){env.*.fm_bits=env.*.fm_bits&(((1 as i64)<<mark.count)-1);}
    }''')
    s=rep(s,'            set[[]u8](&env.*.types, i, ty);','''            if(env.*.fm_gen>0){
                cg_fm_bump(env);
                if(i<32){let bit:i64=(1 as i64)<<i;env.*.fm_bits=env.*.fm_bits^(env.*.fm_bits&bit);}
            }
            set[[]u8](&env.*.types, i, ty);''',2)
    s=rep(s,'    push[[]u8](&env.*.names, name);','''    if(env.*.fm_gen>0){cg_fm_bump(env);}
    push[[]u8](&env.*.names, name);''',2)
    return s
edit('native/ncodegen_env.syl',env)
def native(s):
    k='struct Cg {'
    s=rep(s,k,'''// Scratch experiment only. One immutable declaration generation per invocation.
struct FmRow {
    owner:*Node, site:*Node, base:*Node, gen:i64, slot:i32, ty:[]u8
}
struct FmMemo {
    rows:ArrayList[FmRow], occupancy:ArrayList[i64], decl_data:i64, decl_count:i32
}
struct FmCounts {
    field_queries:i64, legacy_scans:i64, hits:i64, fills:i64, replacements:i64, stale:i64
}
''' + k + '''
    fm:*FmMemo,
    fmcount:*FmCounts,
    fm_owner:*Node,''')
    k='fn cg_expr_type(n: *Node, env: *Env, syms: ArrayList[FnSym], cg: *Cg) []u8 {'
    s=rep(s,k,'''fn cg_fm_index(n:*Node)i32 {
    let a:i64=n as i64;
    return (((a>>4)^(a>>12)^(a>>19))&511) as i32;
}
fn cg_fm_frozen(cg:*Cg)i32 {
    if(cg.*.fm==null as *FmMemo||cg.*.fm_owner==null as *Node){return 0;}
    return (cg.*.decls.data as i64==cg.*.fm.*.decl_data&&cg.*.decls.len==cg.*.fm.*.decl_count) as i32;
}
fn cg_fm_get(cg:*Cg,env:*Env,n:*Node,base:*Node)[]u8 {
    let m:*FmMemo=cg.*.fm;
    if(m.*.rows.cap==0||cg_fm_frozen(cg)==0){return "";}
    let ix:i32=cg_fm_index(n);
    let bit:i64=(1 as i64)<<(ix&31);
    if((m.*.occupancy.data[ix>>5]&bit)==0){return "";}
    let row:*FmRow=&m.*.rows.data[ix];
    if(row.*.owner!=cg.*.fm_owner||row.*.site!=n||row.*.base!=base){return "";}
    if(row.*.gen!=env.*.fm_gen||row.*.slot<0||row.*.slot>=32||
        (env.*.fm_bits&((1 as i64)<<row.*.slot))==0){
        if(cg.*.fmcount!=null as *FmCounts){cg.*.fmcount.*.stale=cg.*.fmcount.*.stale+1;}
        return "";
    }
    if(cg.*.fmcount!=null as *FmCounts){cg.*.fmcount.*.hits=cg.*.fmcount.*.hits+1;}
    return row.*.ty;
}
fn cg_fm_scalar(s:[]u8)i32 {
    return (@strEq(s,"i8")||@strEq(s,"u8")||@strEq(s,"i16")||@strEq(s,"u16")||
        @strEq(s,"i32")||@strEq(s,"u32")||@strEq(s,"i64")||@strEq(s,"u64")||
        @strEq(s,"f32")||@strEq(s,"f64")) as i32;
}
fn cg_fm_put(cg:*Cg,env:*Env,n:*Node,f:Field,base_ty:[]u8,sd:StructDecl,raw:[]u8,ty:[]u8)void{
    if(cg_fm_frozen(cg)==0||env.*.fm_gen<=0||env.*.fm_bits==0||
        sd.tparams.len!=0||sd.repr_c!=0||sd.annots.len!=0||
        !@strEq(sd.name,base_ty)||!@strEq(raw,ty)||cg_fm_scalar(ty)==0){return;}
    let slot:i32=0-1;
    switch(f.base.*){
        .id=>|x|{
            let i:i32=env.*.names.len-1;
            while(i>=0){
                if(@strEq(env.*.names.data[i],x.name)){
                    if(i<32&&(env.*.fm_bits&((1 as i64)<<i))!=0&&env.*.byref.data[i]==1&&
                       @strEq(env.*.types.data[i],base_ty)){slot=i;}
                    i=0-1;
                }else{i=i-1;}
            }
        }
        else=>{}
    }
    if(slot<0){return;}
    let m:*FmMemo=cg.*.fm;
    if(m.*.rows.cap==0){
        m.*.rows=make[FmRow](512);
        m.*.occupancy=make[i64](16);
        let j:i32=0;
        while(j<16){push[i64](&m.*.occupancy,0);j=j+1;}
    }
    let ix:i32=cg_fm_index(n);
    let bit:i64=(1 as i64)<<(ix&31);
    if(cg.*.fmcount!=null as *FmCounts){
        cg.*.fmcount.*.fills=cg.*.fmcount.*.fills+1;
        if((m.*.occupancy.data[ix>>5]&bit)!=0&&
            (m.*.rows.data[ix].owner!=cg.*.fm_owner||m.*.rows.data[ix].site!=n)){
            cg.*.fmcount.*.replacements=cg.*.fmcount.*.replacements+1;
        }
    }
    m.*.rows.data[ix]=FmRow{.owner=cg.*.fm_owner,.site=n,.base=f.base,.gen=env.*.fm_gen,.slot=slot,.ty=ty};
    m.*.occupancy.data[ix>>5]=m.*.occupancy.data[ix>>5]|bit;
}
''' + k)
    s=rep(s,'''        .fld => |f| {
            // s.field — if''','''        .fld => |f| {
            if(cg.*.fmcount!=null as *FmCounts){cg.*.fmcount.*.field_queries=cg.*.fmcount.*.field_queries+1;}
            // s.field — if''')
    s=rep(s,'''            // OPTIONAL field access: o.has → scalar (i32); o.val → T; o.? → T.
            let obt0:''','''            if(cg.*.fm!=null as *FmMemo&&env.*.fm_gen>0&&env.*.fm_bits!=0){
                let cached:[]u8=cg_fm_get(cg,env,n,f.base);
                if(cached.len>0){return cached;}
            }
            // OPTIONAL field access: o.has → scalar (i32); o.val → T; o.? → T.
            let obt0:''')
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
    s=rep(s,old,'''            if(cg.*.fmcount!=null as *FmCounts){cg.*.fmcount.*.legacy_scans=cg.*.fmcount.*.legacy_scans+1;}
            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };
            if (cg_find_struct(cg, sname, &sd) == 1) {
                let i: i32 = 0;
                while (i < len[Param](sd.fields)) {
                    if (@strEq(get[Param](sd.fields, i).name, f.fname)) {
                        let raw:[]u8=get[Param](sd.fields, i).pty;
                        let ty:[]u8=cg_norm_type(raw);
                        if(cg.*.fm!=null as *FmMemo&&env.*.fm_gen>0&&env.*.fm_bits!=0){
                            cg_fm_put(cg,env,n,f,bt2,sd,raw,ty);
                        }
                        return ty;
                    }
                    i = i + 1;
                }
            }
            return "";''')
    old='''            pdisp = cg_slot_alloc_br(&env, p.name, pty, 1, 1);   // byref pointer'''
    s=rep(s,old,old+'''
            if(cg.*.fm_owner!=null as *Node&&i<32&&env.names.len==i+1&&
               @strEq(p.pty,pty)&&@strEq(env.names.data[i],p.name)){
                env.fm_bits=env.fm_bits|((1 as i64)<<i);
                if(env.fm_gen==0){env.fm_gen=1;}
            }''')
    key='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
    s=rep(s,key,key+'''
    return lower_program_mode_cpu_fm(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,
        allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,null as *FmMemo,null as *FmCounts);
}
fn lower_program_mode_cpu_fm(decls0in:ArrayList[*Node],errout:*i32,dataout:*ArrayList[u8],
    dynamic_mode:i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,
    sanitize_memory:i32,v2_edition:i32,object_mode:i32,fm:*FmMemo,fmcount:*FmCounts)ArrayList[Instr]{''')
    old='    let decls: ArrayList[*Node] = cg_expand_generics(decls0);'
    s=rep(s,old,old+'''
    let fm_origin_offset:i32=decls0.len-decls0in.len;
    if(fm!=null as *FmMemo){fm.*.decl_data=decls.data as i64;fm.*.decl_count=decls.len;}''')
    s=rep(s,'        .cur_fn = "",','        .fm=fm,.fmcount=fmcount,.fm_owner=null as *Node,\n        .cur_fn = "",')
    s=rep(s,'                        cg_lower_fn(&out, f, lbl, syms, &cg);','''                        cg.fm_owner=null as *Node;
                        if(fm!=null as *FmMemo&&di>=fm_origin_offset&&di-fm_origin_offset<decls0in.len&&
                           decls0in.data[di-fm_origin_offset]==d2&&cg_is_clos_name(f.name)==0&&f.cap_names.len==0){
                            cg.fm_owner=d2;
                        }
                        cg_lower_fn(&out, f, lbl, syms, &cg);''')
    return s
edit('native/ncodegen.syl',native)
driver=a.driver_source.read_text()
driver=rep(driver,'    if(_zag_argc()!=3){return 1;}', '''    let argc:i32=_zag_argc();
    if(argc!=4&&argc!=5){return 1;}
    let mode:[]u8=_zag_arg(3);
    if(!@strEq(mode,"base")&&!@strEq(mode,"memo")){return 1;}
    if(argc==5&&!@strEq(_zag_arg(4),"count")){return 1;}''')
driver=rep(driver,'''    let raw:ArrayList[Instr]=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
        cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);''',
'''    let m:FmMemo=FmMemo{.decl_data=0,.decl_count=0};
    let q:FmCounts=FmCounts{.field_queries=0,.legacy_scans=0,.hits=0,.fills=0,.replacements=0,.stale=0};
    let mp:*FmMemo=null as *FmMemo;
    let qp:*FmCounts=null as *FmCounts;
    if(@strEq(mode,"memo")){mp=&m;}
    if(argc==5){qp=&q;}
    let raw:ArrayList[Instr]=make[Instr](1);
    if(zir_native_subset_supported(auth)==1){
        raw=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);
    }else{
        raw=lower_program_mode_cpu_fm(auth.ast_bridge,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,mp,qp);
    }
    if(m.rows.cap>0){free[FmRow](&m.rows);free[i64](&m.occupancy);}
    if(argc==5){fm_print_counts(&q);}''')
k='fn main() i32 {'
driver=rep(driver,k,'''fn fm_line_add(s:[]u8,n:i64)[]u8{
    return _zag_str_concat(_zag_str_concat(s,"|"),_zag_i64_to_str(n));
}
fn fm_print_counts(q:*FmCounts)void{
    let s:[]u8=fm_line_add("MEMO_TOTAL",q.*.field_queries);
    s=fm_line_add(s,q.*.legacy_scans);
    s=fm_line_add(s,q.*.hits);
    s=fm_line_add(s,q.*.fills);
    s=fm_line_add(s,q.*.replacements);
    s=fm_line_add(s,q.*.stale);
    _zag_eprintln(s);
}
''' +k)
(out/'selfhost/native/research_field_memo.syl').write_text(driver)
