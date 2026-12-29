from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])
s=p.read_text()
assert sha256(p.read_bytes()).hexdigest()=='49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443'
def rep(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
rep('struct Cg {','struct Cg {\n    ip_enabled:i32,\n    ip_update:*Node,')
rep('    let cg: Cg = Cg{','    let cg: Cg = Cg{\n        .ip_enabled=ip_enabled,\n        .ip_update=null as *Node,')
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr]'
rep(head+' {',head+''' {
    return lower_program_induction_probe(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);
}
'''+head.replace('lower_program_mode_cpu','lower_program_induction_probe').replace('object_mode:i32)','object_mode:i32,ip_enabled:i32)')+' {')
rep('fn cg_lower_block(', (Path(__file__).resolve().parent/'proof.syl').read_text()+'\nfn cg_lower_block(')
pre,s=s.split('fn cg_lower_block(',1)
rep('''    let i: i32 = 0;
    while (i < len[*Node](body)) {
        cg_lower_stmt(out, get[*Node](body, i), env, syms, cg);
        i = i + 1;
    }''','''    let i: i32 = 0;
    let prior_fresh:i32=0;
    let earlier_fresh:i32=0;
    while (i < len[*Node](body)) {
        let stmt:*Node=get[*Node](body,i);
        let saved:*Node=cg.*.ip_update;
        let fresh:i32=0;
        if(cg.*.ip_enabled>0&&cg.*.v2_edition==0&&cg.*.safety_checked==0&&cg.*.sanitize_memory==0){
            fresh=ip_fresh(stmt,env,cg);
            if(i>0&&prior_fresh==1){
                let bound_let:*Node=null as *Node;
                if(cg.*.ip_enabled==2&&i>1&&earlier_fresh==1){bound_let=get[*Node](body,i-2);}
                let fact:*Node=ip_check(get[*Node](body,i-1),stmt,bound_let,env,cg);
                if(fact!=null as *Node){cg.*.ip_update=fact;}
            }
        }
        cg_lower_stmt(out,stmt,env,syms,cg);
        cg.*.ip_update=saved;
        earlier_fresh=prior_fresh;
        prior_fresh=fresh;
        i = i + 1;
    }''')
s=pre+'fn cg_lower_block('+s
rep('''        .assign => |a| {
            if (@strEq(cg_expr_type(a.target, env, syms, cg), "AtomicI64"))''','''        .assign => |a| {
            if(n==cg.*.ip_update){
                let name:[]u8=ip_name(a.target);
                let disp:i32=cg_slot_find(env.*,name);
                if(disp!=cg_not_found()&&@strEq(cg_slot_type(env.*,name),"i32")){
                    push[Instr](out,i_load(R_RAX(),R_RBP(),disp));
                    push[Instr](out,i_add_imm(R_RAX(),1));
                    push[Instr](out,i_store(R_RBP(),disp,R_RAX()));
                    return;
                }
            }
            if (@strEq(cg_expr_type(a.target, env, syms, cg), "AtomicI64"))''')
p.write_text(s)
