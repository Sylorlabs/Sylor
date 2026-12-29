"""Private AST-emitter witness. Standalone source archive only."""
from hashlib import sha256
from pathlib import Path
import sys

p=Path(sys.argv[1]); raw=p.read_text()
assert sha256(p.read_bytes()).hexdigest()=='49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443'
def rep(old,new):
    global raw
    assert raw.count(old)==1,old
    raw=raw.replace(old,new)
rep('struct Cg {','struct Cg {\n    range_probe: i32,')
rep('    let cg: Cg = Cg{','    let cg: Cg = Cg{\n        .range_probe = range_probe,')
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr]'
rep(head+' {',head+''' {
    return lower_program_range_probe(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);
}
'''+head.replace('lower_program_mode_cpu','lower_program_range_probe').replace('object_mode:i32)','object_mode:i32,range_probe:i32)')+' {')
headline='fn cg_lower_expr(out: *ArrayList[Instr], n: *Node, env: *Env, syms: ArrayList[FnSym], cg: *Cg) void'
rep(headline+' {',headline+''' {
    cg_lower_expr_range_probe(out,n,env,syms,cg,null as *i32);
}
'''+headline.replace('cg_lower_expr(', 'cg_lower_expr_range_probe(').replace('cg: *Cg)', 'cg: *Cg, fact:*i32)')+' {')
# Attach the fact to the actual ordinary []u8 load, not just type or shape.
rep('''                if (word == 0) {
                    push[Instr](out, i_load8(R_RAX(), R_RAX(), 0));
                } else {
                    push[Instr](out, i_load(R_RAX(), R_RAX(), 0));
                }''','''                if (word == 0) {
                    push[Instr](out, i_load8(R_RAX(), R_RAX(), 0));
                    if(fact!=null as *i32 && @strEq(ixt,"[]u8")){fact.*=255;}
                } else {
                    push[Instr](out, i_load(R_RAX(), R_RAX(), 0));
                }''')
rep('''            cg_lower_expr(out, cst.expr, env, syms, cg);   // pushes source value
            if (tf == 1 && sf == 0) {''','''            let actual_max:i32=0-1;
            if(cg.*.range_probe==1 && @strEq(stp,"u8") &&
               (@strEq(cst.target,"i32")||@strEq(cst.target,"u32")||@strEq(cst.target,"u8"))){
                cg_lower_expr_range_probe(out,cst.expr,env,syms,cg,&actual_max);
            }else{cg_lower_expr(out,cst.expr,env,syms,cg);}
            if(actual_max==255){return;}
            if (tf == 1 && sf == 0) {''')
p.write_text(raw)
