import argparse,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('root','focus','oracle','tag_fixture','tag_closure','work'):p.add_argument(k,type=Path)
a=p.parse_args()
root,focus,oracle,tag,tag_closure,work=[getattr(a,k).resolve() for k in ('root','focus','oracle','tag_fixture','tag_closure','work')]
git=lambda *q:subprocess.check_output(['git','-C',root,*q],text=True).strip()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert git('rev-parse','HEAD')=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not git('status','--porcelain','--untracked-files=no')
assert not work.is_relative_to(Path(git('rev-parse','--show-toplevel')))
assert sha(focus.read_bytes())=='a8cc9e2329b512f50fee92d0337e195644e03815f722cd0daa607a87a1cf1d3f'
ast=root/'selfhost/ast.syl'
ast_hash='9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7'
assert sha(ast.read_bytes())==ast_hash
body=ast.read_text().split('fn node_code(n: *Node) i32 {',1)[1].split('\n}\n',1)[0]
uni=ast.read_text().split('union Node {',1)[1].split('\n}\n',1)[0]
fields=re.findall(r'^\s*(\w+):\s*(\w+),$',uni,re.M)
arms=re.findall(r'^\s*\.(\w+)\s*=>\s*\|_x\|\s*(\d+),$',body,re.M)
want=[1,2,3,4,5,0,0,9,6,7,37,8,10,11,12,13,14,15,16,17,18,19,20,30,31,32,33,34]
assert len(fields)==28 and len(arms)==26 and len(dict(arms))==26
assert [int(dict(arms).get(k,0)) for k,v in fields]==want
assert set(dict(fields))-set(dict(arms))=={'break_','continue_'}
d=work/'overlay'
assert not d.exists()
d.mkdir(parents=True)
for k in ('selfhost','std'):
    shutil.copytree(root/k,d/k,ignore=shutil.ignore_patterns('.zag-cache','.zagd.semantic-ready','.zagd'))
shutil.copy2(root/'sylor.mod',d)
ref=d/'selfhost/native/node_tag_refs';ref.mkdir()
groups=json.loads(oracle.read_text())
assert set(groups)=={'trace','timed'}
# Trust the reviewed caller graph, not a caller-supplied digest list.
approved={'trace': {'selfhost/ast.syl': '9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7', 'selfhost/diag.syl': '1f6133c6f39fd8180e6307ceb7b844eafd95258821955b99897b484064863c51', 'selfhost/lex.syl': '526fb7c31186be0a1d967890fe59c9084708076192e33d7e16d15a189b486cd1', 'selfhost/package_resolve.syl': '6fbae70787f3f4d01121e006bb242e5cf1e4c8fe4dd29fc4cb8eca62386dea0a', 'selfhost/parse.syl': 'c5245cafe4708806cc88c7747b4bb7499d58c9aa9f01ba127c122fc46cee25c9', 'selfhost/research_parser_frontend.syl': '13f7146ebd259f4d1b4edbc7cc284a00951b4880efdc64c7eb0e05d8be7e5374', 'selfhost/script_inference.syl': '2fa54461f36be003833371c9a1c651b8a76d7fc48e5d3c6ea9ee554af020cbf6', 'selfhost/script_interpolation_parse.syl': '73b6a4952580e8a2c436cf3fbe4ad53ecbb12dd21d846d77da9d288fa05fae99', 'selfhost/script_json_parse.syl': 'bff2c009cfde0444c45424dbf1bfef77020c8d727cc1427158e7be7dd43a19ee', 'selfhost/script_map_parse.syl': 'a2463f8ea3dbf15ebabc69b3dcf2a51b27f2ecf93cdbb36467dddbb0ffadb57f', 'selfhost/script_syntax.syl': 'ff7b59e1adc18ec2443c5c6e18590641a74282e2530244590362503aa0fa3198', 'selfhost/vsa_type.syl': 'ff7dfa2028a9327dc7e7b3adaf455ff6cda2333eeadc601a1c4de6322110d1ed', 'std/list.syl': '002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608', 'std/rt.syl': 'c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec'}, 'timed': {'selfhost/ast.syl': '9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7', 'selfhost/diag.syl': '1f6133c6f39fd8180e6307ceb7b844eafd95258821955b99897b484064863c51', 'selfhost/lex.syl': '526fb7c31186be0a1d967890fe59c9084708076192e33d7e16d15a189b486cd1', 'selfhost/package_resolve.syl': '6fbae70787f3f4d01121e006bb242e5cf1e4c8fe4dd29fc4cb8eca62386dea0a', 'selfhost/parse.syl': '25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8', 'selfhost/research_parser_frontend.syl': 'edd105e69279e9bd65f50165c8183826aae82da86d7305b9a472ab62b42a0838', 'selfhost/script_inference.syl': '2fa54461f36be003833371c9a1c651b8a76d7fc48e5d3c6ea9ee554af020cbf6', 'selfhost/script_interpolation_parse.syl': '73b6a4952580e8a2c436cf3fbe4ad53ecbb12dd21d846d77da9d288fa05fae99', 'selfhost/script_json_parse.syl': 'bff2c009cfde0444c45424dbf1bfef77020c8d727cc1427158e7be7dd43a19ee', 'selfhost/script_map_parse.syl': 'a2463f8ea3dbf15ebabc69b3dcf2a51b27f2ecf93cdbb36467dddbb0ffadb57f', 'selfhost/script_syntax.syl': 'ff7b59e1adc18ec2443c5c6e18590641a74282e2530244590362503aa0fa3198', 'selfhost/vsa_type.syl': 'ff7dfa2028a9327dc7e7b3adaf455ff6cda2333eeadc601a1c4de6322110d1ed', 'std/list.syl': '002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608', 'std/rt.syl': 'c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec'}}
for kind,g in groups.items():
    gp=Path(g['entry'])
    assert gp.is_absolute() and gp.name=='research_parser_frontend.syl'
    base=gp.parent.parent
    declared={str(Path(p).relative_to(base)):h for p,h in g['modules']}
    assert declared==approved[kind] and len(g['modules'])==len(declared)
    assert all(Path(p).resolve()==Path(p) for p,h in g['modules'])
tag_template=re.sub(r'(?<=@import\(")[^"]+','PINNED_AST',tag.read_text(),count=1)
assert sha(tag_template.encode())=='47295c0299461b938b706f31dc46dbe4abd103828385ab78cee2b71399ced93f'
inputs=work/'inputs';inputs.mkdir(exist_ok=True)
newtag=inputs/'tag-baseline.syl'
assert tag.read_text().count('@import(')==1
newtag.write_text(re.sub(r'(?<=@import\(")[^"]+',os.path.relpath(ast,inputs),tag.read_text(),count=1))
tagmods=[Path(x) for x in tag_closure.read_text().splitlines() if x!='<root>']
assert tagmods==[ast,root/'std/list.syl',root/'std/rt.syl']
groups['tags']={'entry':str(newtag),'entry_sha256':sha(newtag.read_bytes()),
    'modules':[[str(f),sha(f.read_bytes())] for f in (newtag,*tagmods)],'module_count':4}
groups['tags']['ast']=str(ast)
for kind in ('trace','timed'):
    g=groups[kind]
    g['ast']=str(Path(g['entry']).with_name('ast.syl'))
    assert dict(g['modules'])[g['ast']]==ast_hash
def q(s):return json.dumps(s,ensure_ascii=True)
expected_native_arms='fn nt_exact_arms(sw:Switch)i32 {\n    if(sw.has_els!=0||sw.els_body.len!=0||sw.arms.len!=26){return 0;}\n'
for i,(tag0,v) in enumerate(arms):
    expected_native_arms+=f'    if(nt_arm(sw.arms.data[{i}],{q(tag0)},{q(v)})==0){{return 0;}}\n'
expected_native_arms+='    return 1;\n}\n'
expected_native_union='fn nt_exact_union(u:UnionDecl)i32 {\n    if(!@strEq(u.name,"Node")||u.fields.len!=28){return 0;}\n'
for i,(key,ty) in enumerate(fields):
    expected_native_union+=f'    if(!@strEq(u.fields.data[{i}].name,{q(key)})||!@strEq(u.fields.data[{i}].pty,{q(ty)})){{return 0;}}\n'
expected_native_union+='    return 1;\n}\n'
# Compare compiler parser's own captured bytes to the input-authorized bytes.
# Deduplicate only identical *bytes*, preserving every exact module path.
unique={}
def emb(path,expected):
    data=Path(path).read_bytes()
    assert sha(data)==expected,path
    if data not in unique:
        unique[data]=f'{len(unique):02}.txt'
        (ref/unique[data]).write_bytes(data)
    return '#embed('+q('node_tag_refs/'+unique[data])+')'
cases=[]
for kind,g in groups.items():
    ent=g['entry'];mods=g['modules'];count=g['module_count']
    assert len(mods)==count and len(dict(mods))==count
    assert dict(mods)[ent]==g['entry_sha256']
    assert g['ast'] in dict(mods)
    chk=''
    for idx,(path,expected) in enumerate(mods):
        key='<root>' if path==ent else path
        chk+=f'        if(@strEq(m.*.path,{q(key)})){{let expected:[]u8={emb(path,expected)};found={idx};same=@strEq(m.*.source,expected) as i32;}}\n'
    cases.append(f'''    if(@strEq(path,{q(ent)})){{
        if(u.modules.len!={count}){{return "";}}
        let seen:i64=0;
        let i:i32=0;
        while(i<u.modules.len){{
            let m:*ResolvedModule=&u.modules.data[i];
            let found:i32=-1;
            let same:i32=0;
{chk}            if(found<0||same==0){{return "";}}
            let bit:i64=1<<found;
            if((seen&bit)!=0){{return "";}}
            seen=seen|bit;
            i=i+1;
        }}
        if(seen!={(1<<count)-1}){{return "";}}
        return {q(g['ast'])};
    }}
''')
gate='fn nt_exact_sources(u:CompilationUnit,path:[]u8)[]u8{\n    if(u.resources.len!=0){return "";}\n'+''.join(cases)+'    return "";\n}\n'
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
h=Path(__file__).resolve().parent
n=d/'selfhost/native/ncodegen.syl'
s=n.read_text()
s=rep(s,'struct Cg {','struct Cg {\n    nt:*NtTrial,\n    nt_active:i32,')
mark='// Lower a switch EXPRESSION: each arm'
assert s.count(mark)==1
s=s.replace(mark,(h/'native_rules.syl').read_text()+expected_native_arms+expected_native_union+'\n'+mark)
s=rep(s,'cg_lower_switch_expr(out, sw, env, syms, cg);','cg_lower_switch_expr(out, n, sw, env, syms, cg);')
i=s.index('fn cg_lower_switch_expr(')
j=s.index('// The VALUE of a switch-expression',i)
f=s[i:j]
f=rep(f,'out: *ArrayList[Instr], sw: Switch','out: *ArrayList[Instr], site:*Node, sw: Switch')
f=rep(f,'''    let kind: i32 = cg_switch_kind(cg, sw, cg_expr_type(sw.subject, env, syms, cg), &uname);
    let blk: i32 = cg_switch_materialize(out, sw, kind, uname, env, syms, cg);''',
'''    let subject_ty:[]u8=cg_expr_type(sw.subject,env,syms,cg);
    let kind:i32=cg_switch_kind(cg,sw,subject_ty,&uname);
    let tag_only:i32=0;
    if(cg.*.nt_active==1&&cg.*.nt!=null as *NtTrial&&site==cg.*.nt.*.site&&
       kind==2&&@strEq(subject_ty,"Node")&&@strEq(uname,"Node")&&
       @strEq(cg_slot_type(env.*,"n"),"*Node")&&cg_slot_byref(env.*,"n")==0&&
       cg_slot_find(env.*,"n")!=cg_not_found()){tag_only=1;}
    let blk:i32=0;
    if(tag_only==1){
        // Same source evaluation and access lowering once, then its first
        // qword only.  No binder observes payload: every arm is a literal.
        blk=cg_slot_scratch_n(env,cg_switch_subject_words(cg,kind,uname));
        cg_lower_expr(out,sw.subject,env,syms,cg);
        push[Instr](out,i_pop(R_RSI()));
        push[Instr](out,i_load(R_RAX(),R_RSI(),0));
        push[Instr](out,i_store(R_RBP(),blk,R_RAX()));
        cg.*.nt.*.emitted=cg.*.nt.*.emitted+1;
    }else{
        blk=cg_switch_materialize(out,sw,kind,uname,env,syms,cg);
    }''')
f=rep(f,'if (kind == 2 && arm.has_cap == 1) {','if (tag_only == 0 && kind == 2 && arm.has_cap == 1) {')
s=s[:i]+f+s[j:]
s=rep(s,'                        cg_lower_fn(&out, f, lbl, syms, &cg);',
'''                        cg.nt_active=nt_final(&cg,d2);
                        cg_lower_fn(&out, f, lbl, syms, &cg);
                        cg.nt_active=0;''')
signature='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
s=rep(s,signature,signature+'''
    return lower_program_mode_cpu_nt(decls0in,errout,dataout,dynamic_mode,allow_popcnt,
        allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,null as *NtTrial);
}
fn lower_program_mode_cpu_nt(decls0in:ArrayList[*Node],errout:*i32,dataout:*ArrayList[u8],
    dynamic_mode:i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,
    sanitize_memory:i32,v2_edition:i32,object_mode:i32,nt:*NtTrial)ArrayList[Instr]{''')
s=rep(s,'        .next = rt_base + RT_COUNT(),','        .nt=nt,.nt_active=0,\n        .next = rt_base + RT_COUNT(),')
n.write_text(s)
f=focus.read_text()
f=rep(f,'fn main() i32 {',(h/'source_gate.syl').read_text()+gate+'\nfn main() i32 {')
f=rep(f,'    if(_zag_argc()!=3){return 1;}','''    let argc:i32=_zag_argc();
    if(argc!=4&&argc!=5){return 1;}
    let mode:[]u8=_zag_arg(3);
    if(!@strEq(mode,"base")&&!@strEq(mode,"tag")){return 1;}
    if(argc==5&&!@strEq(_zag_arg(4),"count")){return 1;}''')
f=rep(f,'''    let raw:ArrayList[Instr]=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
        cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);''',
'''    let c:NtTrial=NtTrial{.owner=null as *Node,.union_node=null as *Node,.site=null as *Node,
        .ast_path="",.source_ok=0,.identity_ok=0,.final_ok=0,.emitted=0};
    let raw:ArrayList[Instr]=make[Instr](1);
    if(@strEq(mode,"base")||zir_native_subset_supported(auth)==1){
        raw=lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,
            cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);
    }else{
        nt_attest(unit,path,&c);
        raw=lower_program_mode_cpu_nt(auth.ast_bridge,&errors,&data,0,cpu.features.popcnt,
            cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&c);
    }
    if(argc==5){
        let s:[]u8=_zag_str_concat("NT_TOTAL|",_zag_i64_to_str(c.source_ok as i64));
        s=_zag_str_concat(s,_zag_str_concat("|",_zag_i64_to_str(c.identity_ok as i64)));
        s=_zag_str_concat(s,_zag_str_concat("|",_zag_i64_to_str(c.final_ok as i64)));
        s=_zag_str_concat(s,_zag_str_concat("|",_zag_i64_to_str(c.emitted as i64)));
        _zag_eprintln(s);
    }''')
driver=d/'selfhost/native/research_node_tag.syl';driver.write_text(f)
(work/'trusted-sources.json').write_text(json.dumps(groups,indent=2)+'\n')
for x in (ast,n,driver): print(sha(x.read_bytes()),x.name,x.stat().st_size)
print(len(unique),'exact reference blobs',sum(map(len,unique)),'bytes')
