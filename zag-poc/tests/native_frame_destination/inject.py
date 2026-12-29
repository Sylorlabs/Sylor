from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def rep(old,new):
 global s
 assert s.count(old)==1,(old,s.count(old))
 s=s.replace(old,new)
rep('struct Cg {','struct Cg {\n    fd_enabled:i32,')
rep('    let cg: Cg = Cg{','    let cg: Cg = Cg{\n        .fd_enabled=fd_enabled,')
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr]'
rep(head+' {',head+' {\n    return lower_program_frame_probe(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);\n}\n'+head.replace('lower_program_mode_cpu','lower_program_frame_probe').replace('object_mode:i32)','object_mode:i32,fd_enabled:i32)')+' {')
rep('fn cg_emit_store_at(out: *ArrayList[Instr], pslot: i32, off: i32) void {','fn cg_emit_store_at(out: *ArrayList[Instr], pslot: i32, off: i32) void {\n    if(pslot>0){push[Instr](out,i_store(R_RBP(),off-pslot,R_RAX()));return;}')
rep('fn cg_lower_struct_lit(',Path(__file__).with_name('proof.syl').read_text()+'\nfn cg_lower_struct_lit(')
rep('    let ps: i32 = cg_pslot_for_frame(out, base, env);\n    if (cg_type_is_union(cg, sn) == 1)', '    let ps: i32 = fd_pick(out,base,nf,s,sn,1,env,cg);\n    if (cg_type_is_union(cg, sn) == 1)')
rep('fn cg_store_struct_fields(out: *ArrayList[Instr], s: StructLit, base: i32, env: *Env, syms: ArrayList[FnSym], cg: *Cg) void {\n    let sn: []u8 = cg_norm_type(cg_slit_sname(s));\n    let ps: i32 = cg_pslot_for_frame(out, base, env);','fn cg_store_struct_fields(out: *ArrayList[Instr], s: StructLit, base: i32, words:i32, declared:[]u8,fresh:i32,env: *Env, syms: ArrayList[FnSym], cg: *Cg) void {\n    let sn: []u8 = cg_norm_type(cg_slit_sname(s));\n    let ok:i32=(fresh==1&&@strEq(sn,declared)) as i32;\n    let ps:i32=fd_pick(out,base,words,s,sn,ok,env,cg);')
rep('                let nf: i32 = cg_agg_words(cg, lty);\n                let base: i32 = cg_slot_alloc_typed(env, l.name, lty, nf);','                let nf: i32 = cg_agg_words(cg, lty);\n                let fresh:i32=(cg_slot_find(env.*,l.name)==cg_not_found()&&cg_global_addr(cg,l.name)==0) as i32;\n                let base: i32 = cg_slot_alloc_typed(env, l.name, lty, nf);')
rep('                            cg_store_struct_fields(out, s, base, env, syms, cg);','                            cg_store_struct_fields(out,s,base,nf,lty,fresh,env,syms,cg);')
p.write_text(s)
