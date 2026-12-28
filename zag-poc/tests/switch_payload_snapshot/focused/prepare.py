import argparse, pathlib, shutil, subprocess, hashlib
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
def rep(s,x,y):
    assert s.count(x)==1,(x,s.count(x))
    return s.replace(x,y)
def sha(x):return hashlib.sha256(x).hexdigest()
native=out/'selfhost/native/ncodegen.syl'
s=native.read_text()
s=rep(s,'struct Cg {','''struct PsTrial {
    mode:i32, count:i32, admitted:i64, legacy:i64, mode_guard:i64, subject:i64,
    owner:i64, layout:i64, grouped:i64, capture:i64
}
struct PsPlan { widths:ArrayList[i32] }
struct Cg {
    ps:*PsTrial,
    ps_sealed:i32,''')
r=(P(__file__).parent/'snapshot_rules.syl').read_text()
needle='// Lower a switch STATEMENT: dispatch to per-arm bodies, with an else fallback.'
s=rep(s,needle,r+'\n'+needle)
k=s.index('fn cg_lower_switch_stmt(');end=s.index('// Coarse result type',k)
stmt=s[k:end]
stmt=rep(stmt,'''    let kind: i32 = cg_switch_kind(cg, sw, cg_expr_type(sw.subject, env, syms, cg), &uname);
    let blk: i32 = cg_switch_materialize(out, sw, kind, uname, env, syms, cg);''',
'''    let actual:[]u8=cg_expr_type(sw.subject,env,syms,cg);
    let kind:i32=cg_switch_kind(cg,sw,actual,&uname);
    let plan:PsPlan=PsPlan{.widths=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0}};
    let snapshot:i32=0;
    let why:i32=0;
    if(cg.*.ps!=null as *PsTrial&&cg.*.ps.*.mode==1){
        why=ps_plan(cg,env,sw,kind,actual,uname,&plan);
        if(why==0){snapshot=1;}
    }
    if(cg.*.ps!=null as *PsTrial&&cg.*.ps.*.count==1){
        if(snapshot==1){cg.*.ps.*.admitted=cg.*.ps.*.admitted+1;}
        else{cg.*.ps.*.legacy=cg.*.ps.*.legacy+1;}
        if(why==1){cg.*.ps.*.mode_guard=cg.*.ps.*.mode_guard+1;}
        if(why==2){cg.*.ps.*.subject=cg.*.ps.*.subject+1;}
        if(why==3){cg.*.ps.*.owner=cg.*.ps.*.owner+1;}
        if(why==4){cg.*.ps.*.layout=cg.*.ps.*.layout+1;}
        if(why==5){cg.*.ps.*.grouped=cg.*.ps.*.grouped+1;}
        if(why==6){cg.*.ps.*.capture=cg.*.ps.*.capture+1;}
    }
    let blk:i32=0;
    if(snapshot==1){
        // Same reserved frame block and same source evaluation. RSI remains
        // unchanged through all tag tests and until the selected copy.
        blk=cg_slot_scratch_n(env,cg_switch_subject_words(cg,kind,uname));
        cg_lower_expr(out,sw.subject,env,syms,cg);
        push[Instr](out,i_pop(R_RSI()));
        ps_copy_words(out,blk,0,1);
    }else{
        blk=cg_switch_materialize(out,sw,kind,uname,env,syms,cg);
    }''')
stmt=rep(stmt,'        push[Instr](out, i_label(body_lbl));\n        let arm_scope:',
'''        push[Instr](out, i_label(body_lbl));
        if(snapshot==1){ps_copy_words(out,blk,1,1+plan.widths.data[ai]);}
        let arm_scope:''')
stmt=rep(stmt,'    push[Instr](out, i_label(end_lbl));\n}', '''    push[Instr](out, i_label(end_lbl));
    if(plan.widths.cap>0){free[i32](&plan.widths);}
}''')
s=s[:k]+stmt+s[end:]
s=rep(s,'    cg.*.cur_fn = f.name;','''    cg.*.ps_sealed=0;
    if(cg.*.ps!=null as *PsTrial&&cg.*.ps.*.mode==1){cg.*.ps_sealed=ps_owner_ok(cg,f);}
    cg.*.cur_fn = f.name;''')
key='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
s=rep(s,key,key+'''
    return lower_program_mode_cpu_ps(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,
        allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,null as *PsTrial);
}
fn lower_program_mode_cpu_ps(decls0in:ArrayList[*Node],errout:*i32,dataout:*ArrayList[u8],
    dynamic_mode:i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,
    sanitize_memory:i32,v2_edition:i32,object_mode:i32,ps:*PsTrial)ArrayList[Instr]{''')
s=rep(s,'        .next = rt_base + RT_COUNT(),','        .ps=ps,.ps_sealed=0,\n        .next = rt_base + RT_COUNT(),')
native.write_text(s)
driver=a.driver_source.read_text()
driver=rep(driver,'    if(_zag_argc()!=3){return 1;}', '''    let argc:i32=_zag_argc();
    if(argc!=4&&argc!=5){return 1;}
    let mode:[]u8=_zag_arg(3);
    if(!@strEq(mode,"base")&&!@strEq(mode,"snapshot")){return 1;}
    if(argc==5&&!@strEq(_zag_arg(4),"count")){return 1;}''')
driver=rep(driver,'''    let raw:ArrayList[Instr]=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
        cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);''',
'''    let trial:PsTrial=PsTrial{.mode=(@strEq(mode,"snapshot") as i32),.count=(argc==5) as i32,
        .admitted=0,.legacy=0,.mode_guard=0,.subject=0,.owner=0,.layout=0,.grouped=0,.capture=0};
    let tp:*PsTrial=null as *PsTrial;
    if(trial.mode==1||trial.count==1){tp=&trial;}
    let raw:ArrayList[Instr]=make[Instr](1);
    if(zir_native_subset_supported(auth)==1){
        raw=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);
    }else{
        raw=lower_program_mode_cpu_ps(auth.ast_bridge,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,tp);
    }
    if(argc==5){
        let rec:[]u8=ps_count_add("PS_TOTAL",trial.admitted);
        rec=ps_count_add(rec,trial.legacy);
        rec=ps_count_add(rec,trial.mode_guard);
        rec=ps_count_add(rec,trial.subject);
        rec=ps_count_add(rec,trial.owner);
        rec=ps_count_add(rec,trial.layout);
        rec=ps_count_add(rec,trial.grouped);
        rec=ps_count_add(rec,trial.capture);
        _zag_eprintln(rec);
    }''')
driver=rep(driver,'fn main() i32 {','''fn ps_count_add(s:[]u8,n:i64)[]u8{
    return _zag_str_concat(_zag_str_concat(s,"|"),_zag_i64_to_str(n));
}
fn main() i32 {''')
f=out/'selfhost/native/research_payload_snapshot.syl';f.write_text(driver)
print('driver_source',sha(a.driver_source.read_bytes()))
print('snapshot_rules',sha(r.encode()))
print('ncodegen',sha(native.read_bytes()))
print('focus_driver',sha(f.read_bytes()))
