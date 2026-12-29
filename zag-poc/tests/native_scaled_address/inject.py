"""Opt-in x86 AST-driver experiment; apply only to a pinned scratch source archive."""
from pathlib import Path
import sys

root=Path(sys.argv[1])
def edit(file,old,new):
    p=root/(file+'.syl')
    s=p.read_text()
    assert s.count(old)==1,(file,old)
    p.write_text(s.replace(old,new))
edit('isa','fn K_VMOVDQU_STORE_IDX()', 'fn K_LEA_INDEX() i32 { return 159; } // dst <- src + index*scale + disp, full-width\nfn K_VMOVDQU_STORE_IDX()')
edit('isa','fn i_lea(dst:', '''fn i_lea_index(dst:i32, base:i32, index:i32, scale_log:i32, disp:i32)Instr{
    return ins6(K_LEA_INDEX(),dst,base,(index*4+scale_log) as i64,disp,0-1);
}
fn i_lea(dst:''')
edit('x86','    if (k == K_LEA()) {','''    if (k == K_LEA_INDEX()) {
        if(ins.imm<0||ins.imm>=64||ins.dst<0||ins.dst>15||ins.src<0||ins.src>15){return 1;}
        let index:i32=(ins.imm/4) as i32;
        if(index==R_RSP()){return 1;}
        rex(buf,1,ext(ins.dst),ext(index),ext(ins.src));
        eb(buf,141);
        mem_idx(buf,ins.dst,ins.src,index,(ins.imm%4) as i32,ins.disp);
        return 0;
    }
    if (k == K_LEA()) {''')
# Model explicit GPR inputs in the optimizer. LEA doesn't set flags.
edit('optimize','if (k == K_LEA())      { set','if (k == K_LEA() || k == K_LEA_INDEX()) { set')
edit('optimize','    if (k == K_LEA())   {','''    if (k == K_LEA_INDEX()) { if(s==r||(ins.imm/4) as i32==r){return 1;}return 0; }
    if (k == K_LEA())   {''')
edit('optimize','k == K_LOAD()    || k == K_LEA()    || k == K_SETCC()', 'k == K_LOAD()    || k == K_LEA() || k == K_LEA_INDEX() || k == K_SETCC()')
edit('optimize','k == K_LEA()     || k == K_NEG()', 'k == K_LEA() || k == K_LEA_INDEX() || k == K_NEG()')
edit('optimize','    if (k == K_LEA())     { set[i32](live','''    if (k == K_LEA_INDEX()) { set[i32](live,d,0);set[i32](live,s,1);set[i32](live,(ins.imm/4) as i32,1);return; }
    if (k == K_LEA())     { set[i32](live''')
edit('vregalloc','k == K_LEA() || k == K_LEA_LBL()', 'k == K_LEA() || k == K_LEA_INDEX() || k == K_LEA_LBL()')
edit('regalloc','if (k == K_LEA())     { return 1; }','if (k == K_LEA() || k == K_LEA_INDEX()) { return 1; }')
# Retain the frame if a direct indexed address can observe it. The only AST
# selection below has base RAX and index RCX, so this is a future-use guard.
edit('regalloc','        if (ra_writes_rbp(ins) == 1)', '''        if(ins.kind==K_LEA_INDEX()&&(ins.src==R_RBP()||(ins.imm/4) as i32==R_RBP())){return 0;}
        if (ra_writes_rbp(ins) == 1)''')
edit('ncodegen','struct Cg {','struct Cg {\n    scaled_probe:i32,')
edit('ncodegen','    let cg: Cg = Cg{','    let cg: Cg = Cg{\n        .scaled_probe=scaled_probe,')
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr]'
edit('ncodegen',head+' {',head+''' {
    return lower_program_scaled_probe(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);
}
'''+head.replace('lower_program_mode_cpu','lower_program_scaled_probe').replace('object_mode:i32)','object_mode:i32,scaled_probe:i32)')+' {')
old='''                    cg_emit_raw_index_address(out,cg,stride);
                    cg_emit_checked_raw_access(out,cg,cg_type_alignment(cg,elemty),stride);
                    if (cg_type_is_agg(cg, elemty) == 1) {'''
edit('ncodegen',old,'''                    if(cg.*.scaled_probe==1&&cg.*.safety_checked==0&&cg.*.sanitize_memory==0&&
                       stride==8&&@strEq(elemty,"i32")){
                        push[Instr](out,i_lea_index(R_RAX(),R_RAX(),R_RCX(),3,0));
                    }else{cg_emit_raw_index_address(out,cg,stride);}
                    cg_emit_checked_raw_access(out,cg,cg_type_alignment(cg,elemty),stride);
                    if (cg_type_is_agg(cg, elemty) == 1) {''')
