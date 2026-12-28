#!/usr/bin/env python3
"""Build a guarded same-image copy-only control using the reviewed Node proof."""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ("root","focus","oracle","tag_fixture","tag_closure","prior","work"):p.add_argument(k,type=Path)
a=p.parse_args()
root,focus,oracle,tags,closure,prior,work=(getattr(a,k).resolve() for k in
   ("root","focus","oracle","tag_fixture","tag_closure","prior","work"))
sha=lambda x:hashlib.sha256(x).hexdigest()
checked=prior/"prepare_verified.py"
assert sha(checked.read_bytes())=="a3406e5a1c685ea2264e832639dc21ed415a5b8a487056108e53596f6e215728"
assert not work.exists()
subprocess.run([sys.executable,checked,root,focus,oracle,tags,closure,work],check=True)
over=work/"overlay/selfhost/native"
assets=over/"node_tag_refs"
n=over/"ncodegen.syl";drv=over/"research_node_tag.syl"
assert sha(n.read_bytes())=="f356f32ac25e3a5ea4043821dcb84570e471d73d5c7744150824ead4192f1764"
groups_path=work/"trusted-sources.json"
groups=json.loads(groups_path.read_text())
quote=lambda x:json.dumps(x,ensure_ascii=True)
def rep(s,x,y):
    assert s.count(x)==1,(x,s.count(x))
    return s.replace(x,y)
s=drv.read_text()
selector="global let nt_switch_mode:i64;"
counters="global let nt_cnt_full:i64;\nglobal let nt_cnt_trim:i64;"
arg_code='''    let flag:[]u8=_zag_arg(INDEX);
    if(flag.len!=1||flag[0]<'0'||flag[0]>'3'){return 3;}
    nt_switch_mode=(flag[0]=='1') as i64;'''
counter_code='''    let f:[]u8=_zag_i64_to_str(nt_cnt_full);
    let t:[]u8=_zag_i64_to_str(nt_cnt_trim);
    _zag_eprintln(_zag_str_concat("NT_RUNTIME|",_zag_str_concat(f,_zag_str_concat("|",t))));
'''
for key,g in groups.items():
    old=Path(g['entry'])
    old_bytes=old.read_bytes()
    old_sha=sha(old_bytes)
    assert old_sha==g['entry_sha256']
    ref=[f for f in assets.iterdir() if f.read_bytes()==old_bytes]
    assert len(ref)==1,(key,ref)
    new=(work/"inputs"/f"toggle-{key}.syl")
    file=old_bytes.decode()
    marks=re.findall(r"^fn main\(\) ?i32 ?\{",file,re.M)
    assert len(marks)==1,(key,marks)
    mark=marks[0]
    needs_count=key in ("tags","trace")
    file=rep(file,mark,selector+"\n"+(counters+"\n" if needs_count else "")+"\n"+mark)
    if key=="tags":
        file=rep(file,mark,mark+'\n    if(_zag_argc()!=2){return 1;}\n'+arg_code.replace("INDEX","1"))
        file=rep(file,"    return 42;\n}",counter_code+"    return 42;\n}")
    else:
        # Relative to new private root, but the old approved parse module
        # and every other module remain identical and at their exact paths.
        parse=old.with_name("parse.syl")
        assert str(parse) in dict(g['modules'])
        path=os.path.relpath(parse,new.parent)
        file=rep(file,'@import("parse.syl")',f'@import("{path}")')
        file=rep(file,"    if(_zag_argc()!=2){return 1;}",
                 "    if(_zag_argc()!=3){return 1;}\n"+arg_code.replace("INDEX","2"))
        if needs_count:file=rep(file,"    return 0;\n}",counter_code+"    return 0;\n}")
    new.write_text(file)
    newhash=sha(new.read_bytes())
    ref[0].write_bytes(new.read_bytes())
    s=rep(s,f"if(@strEq(path,{quote(str(old))}))",f"if(@strEq(path,{quote(str(new))}))")
    g['entry']=str(new);g['entry_sha256']=newhash
    g['modules']=[[str(new),newhash] if f==str(old) else [f,h] for f,h in g['modules']]
    # The root module's key remains <root>; only its pinned bytes/entry path change.
    assert len(dict(g['modules']))==g['module_count']
drv.write_text(s)
groups_path.write_text(json.dumps(groups,indent=2)+"\n")

s=n.read_text()
i=s.index("fn cg_lower_switch_expr(");j=s.index("// The VALUE of a switch-expression",i)
fn=s[i:j]
initial=fn.index("    let tag_only:i32=0;")
end=fn.index("    let result_ty:",initial)
fn=fn[:initial]+'''    let selector:i64=0;
    let full_count:i64=0;
    let trim_count:i64=0;
    if(cg.*.nt_active==1&&cg.*.nt!=null as *NtTrial&&site==cg.*.nt.*.site&&
       kind==2&&@strEq(subject_ty,"Node")&&@strEq(uname,"Node")&&
       @strEq(cg_slot_type(env.*,"n"),"*Node")&&cg_slot_byref(env.*,"n")==0&&
       cg_slot_find(env.*,"n")!=cg_not_found()&&nt_all_binders_address_only(cg,sw)==1){
        if(@strEq(cg_global_type(cg,"nt_switch_mode"),"i64")){
            selector=cg_global_addr(cg,"nt_switch_mode");
            full_count=cg_global_addr(cg,"nt_cnt_full");
            trim_count=cg_global_addr(cg,"nt_cnt_trim");
            if(full_count!=0||trim_count!=0){
                if(full_count==0||trim_count==0||!@strEq(cg_global_type(cg,"nt_cnt_full"),"i64")||
                    !@strEq(cg_global_type(cg,"nt_cnt_trim"),"i64")){selector=0;}
            }
        }
    }
    let blk:i32=0;
    if(selector!=0){
        let words:i32=cg_switch_subject_words(cg,kind,uname);
        blk=cg_slot_scratch_n(env,words);
        // Preserve one original receiver/access lowering and one tag load.
        cg_lower_expr(out,sw.subject,env,syms,cg);
        push[Instr](out,i_pop(R_RSI()));
        push[Instr](out,i_load(R_RAX(),R_RSI(),0));
        push[Instr](out,i_store(R_RBP(),blk,R_RAX()));
        let trim:i32=cg_fresh(cg);
        push[Instr](out,i_mov_imm(R_RCX(),selector));
        push[Instr](out,i_load(R_RDX(),R_RCX(),0));
        push[Instr](out,i_cmp_imm(R_RDX(),1));
        push[Instr](out,i_je(trim));
        if(full_count!=0){nt_emit_count(out,full_count);}
        let k:i32=1;
        while(k<words){
            push[Instr](out,i_load(R_RAX(),R_RSI(),8*k));
            push[Instr](out,i_store(R_RBP(),blk+8*k,R_RAX()));
            k=k+1;
        }
        if(trim_count!=0){
            let join:i32=cg_fresh(cg);
            push[Instr](out,i_jmp(join));
            push[Instr](out,i_label(trim));
            nt_emit_count(out,trim_count);
            push[Instr](out,i_label(join));
        }else{
            push[Instr](out,i_label(trim));
        }
        cg.*.nt.*.emitted=cg.*.nt.*.emitted+1;
    }else{
        blk=cg_switch_materialize(out,sw,kind,uname,env,syms,cg);
    }
'''+fn[end:]
fn=rep(fn,"if (tag_only == 0 && kind == 2 && arm.has_cap == 1) {",
          "if (kind == 2 && arm.has_cap == 1) {")
helpers='''// This control keeps address-only binder instructions in both runtime
// arms. Refuse any legacy scalar binder, which would read snapshot bytes.
fn nt_all_binders_address_only(cg:*Cg,sw:Switch)i32{
    let i:i32=0;
    while(i<sw.arms.len){
        let a:SwitchArm=sw.arms.data[i];
        if(a.has_cap!=1||a.tags.len!=1){return 0;}
        let ty:[]u8=cg_norm_type(cg_union_payload_type(cg,"Node",a.tags.data[0]));
        if(ty.len==0||cg_type_is_agg(cg,ty)!=1){return 0;}
        i=i+1;
    }
    return 1;
}
fn nt_emit_count(out:*ArrayList[Instr],addr:i64)void{
    push[Instr](out,i_mov_imm(R_RCX(),addr));
    push[Instr](out,i_load(R_RDX(),R_RCX(),0));
    push[Instr](out,i_add_imm(R_RDX(),1));
    push[Instr](out,i_store(R_RCX(),0,R_RDX()));
}

'''
n.write_text(s[:i]+helpers+fn+s[j:])
assert "fn node_origin_stable_id" not in n.read_text() # untouched imported parse
rec={"ncodegen":sha(n.read_bytes()),"focused_source":sha(drv.read_bytes()),
     "approved_root_digests":{k:v['entry_sha256'] for k,v in groups.items()}}
(work/"toggle-source-pins.json").write_text(json.dumps(rec,indent=2)+"\n")
print(json.dumps(rec,indent=2))
