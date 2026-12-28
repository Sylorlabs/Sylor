import argparse, pathlib, shutil, subprocess, hashlib
P=pathlib.Path
p=argparse.ArgumentParser()
p.add_argument('root',type=P);p.add_argument('out',type=P);p.add_argument('driver_source',type=P);p.add_argument('resolver_source',type=P)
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
def rep(s,x,y):
    assert s.count(x)==1,(x,s.count(x))
    return s.replace(x,y)
def sha(x):return hashlib.sha256(x).hexdigest()
r=a.resolver_source.read_text()
assert r.count('fn cg_ordinary_field_type_view(')==1
r=rep(r,'let d:*Node=get[*Node](cg.*.decls,di);','let d:*Node=cg.*.decls.data[di];')
r=rep(r,'let p:Param=get[Param](s.fields,i);\n                        if(@strEq(p.name,fname)){return cg_norm_type(p.pty);}',
    'let p:*Param=&s.fields.data[i];\n                        if(@strEq(p.*.name,fname)){return cg_norm_type(p.*.pty);}')
native=out/'selfhost/native/ncodegen.syl'
s=native.read_text()
s=rep(s,'struct Cg {','''struct FvTrial { use_view:i32, count:i32, legacy:i64, view:i64 }
struct Cg {
    fv:*FvTrial,''')
key='fn cg_expr_type(n: *Node, env: *Env, syms: ArrayList[FnSym], cg: *Cg) []u8 {'
s=rep(s,key,r+'\n'+key)
needle='''            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };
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
s=rep(s,needle,'''            if(cg.*.fv!=null as *FvTrial){
                if(cg.*.fv.*.use_view==1){
                    if(cg.*.fv.*.count==1){cg.*.fv.*.view=cg.*.fv.*.view+1;}
                    return cg_ordinary_field_type_view(cg,sname,f.fname);
                }
                if(cg.*.fv.*.count==1){cg.*.fv.*.legacy=cg.*.fv.*.legacy+1;}
            }
'''+needle)
key='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
s=rep(s,key,key+'''
    return lower_program_mode_cpu_fv(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,
        allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,null as *FvTrial);
}
fn lower_program_mode_cpu_fv(decls0in:ArrayList[*Node],errout:*i32,dataout:*ArrayList[u8],
    dynamic_mode:i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,
    sanitize_memory:i32,v2_edition:i32,object_mode:i32,fv:*FvTrial)ArrayList[Instr]{''')
s=rep(s,'        .next = rt_base + RT_COUNT(),','        .fv = fv,\n        .next = rt_base + RT_COUNT(),')
assert s.count('let bt2: []u8 = cg_expr_type(f.base, env, syms, cg);')==2
native.write_text(s)
driver=a.driver_source.read_text()
driver=rep(driver,'    if(_zag_argc()!=3){return 1;}', '''    let argc:i32=_zag_argc();
    if(argc!=4&&argc!=5){return 1;}
    let mode:[]u8=_zag_arg(3);
    if(!@strEq(mode,"base")&&!@strEq(mode,"view")){return 1;}
    if(argc==5&&!@strEq(_zag_arg(4),"count")){return 1;}''')
driver=rep(driver,'''    let raw:ArrayList[Instr]=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
        cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);''',
'''    let fv:FvTrial=FvTrial{.use_view=(@strEq(mode,"view") as i32),.count=(argc==5) as i32,.legacy=0,.view=0};
    let fvp:*FvTrial=null as *FvTrial;
    if(fv.use_view==1||fv.count==1){fvp=&fv;}
    let raw:ArrayList[Instr]=make[Instr](1);
    if(zir_native_subset_supported(auth)==1){
        raw=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);
    }else{
        raw=lower_program_mode_cpu_fv(auth.ast_bridge,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,fvp);
    }
    if(argc==5){
        let rec:[]u8=_zag_str_concat("VIEW_TOTAL|",_zag_i64_to_str(fv.legacy));
        rec=_zag_str_concat(_zag_str_concat(rec,"|"),_zag_i64_to_str(fv.view));
        _zag_eprintln(rec);
    }''')
f=out/'selfhost/native/research_field_view.syl';f.write_text(driver)
print('driver_source',sha(a.driver_source.read_bytes()))
print('resolver_source',sha(a.resolver_source.read_bytes()))
print('ncodegen',sha(native.read_bytes()))
print('focus_driver',sha(f.read_bytes()))
