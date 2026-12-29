from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(file, replacements):
 p=root/file;s=p.read_text()
 for old,new in replacements:
  assert s.count(old)==1,(file,old,s.count(old))
  s=s.replace(old,new)
 p.write_text(s)
edit('isa.syl',[
 ('fn K_MOV_RR()', 'fn K_MOVSXD() i32 { return 159; } // REX.W 63 /r, sign-extend source dword\nfn K_MOV_RR()'),
 ('fn i_mov_rr(', 'fn i_movsxd(dst:i32,src:i32) Instr { return ins6(159,dst,src,0,0,0-1); }\nfn i_mov_rr(')])
edit('x86.syl', [('    if (k == K_MOV_RR()) { rex', '    if (k == K_MOVSXD()) { rex(buf,1,ext(ins.dst),0,ext(ins.src)); eb(buf,99); eb(buf,modrm_rr(ins.dst,ins.src)); return 0; }\n    if (k == K_MOV_RR()) { rex')])
edit('optimize.syl', [
 ('    if (k == K_LOAD())     { set[i32](known', '    if (k == K_MOVSXD()) { set[i32](known,ins.dst,0); return; }\n    if (k == K_LOAD())     { set[i32](known'),
 ('    if (k == K_MOV_RR())  { if (s == r)', '    if (k == K_MOV_RR() || k == K_MOVSXD()) { if (s == r)'),
 ('    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_POP() ||', '    if (k == K_MOVSXD()) { if (d == r && ins.src != r) { return 1; } return 0; }\n    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_POP() ||'),
 ('    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_ADD_RR()', '    if (k == K_MOVSXD()) { if (ins.dst == R) { return 1; } return 0; }\n    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_ADD_RR()'),
 ('    if (k == K_CMP_RR())  { set[i32](live', '    if (k == K_MOVSXD()) { set[i32](live,d,0); set[i32](live,s,1); return; }\n    if (k == K_CMP_RR())  { set[i32](live')])
edit('regalloc.syl',[('    if (k == K_MOV_RR())  { return 1; }','    if (k == K_MOV_RR() || k == K_MOVSXD()) { return 1; }')])
edit('vregalloc.syl',[('    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_ADD_RR()','    if (k == K_MOVSXD()) { return 1; }\n    if (k == K_MOV_IMM() || k == K_MOV_RR() || k == K_ADD_RR()')])
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr]'
edit('ncodegen.syl', [
 ('struct Cg {','struct Cg {\n    width_enabled:i32,'),
 ('    let cg: Cg = Cg{','    let cg: Cg = Cg{\n        .width_enabled=width_enabled,'),
 (head+' {',head+' {\n    return lower_program_width_probe(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);\n}\n'+head.replace('lower_program_mode_cpu','lower_program_width_probe').replace('object_mode:i32)','object_mode:i32,width_enabled:i32)')+' {'),
 ('fn cg_emit_sext_i32_reg(','''fn cg_width_sext(out:*ArrayList[Instr],cg:*Cg) void {
    if(cg.*.width_enabled>0&&cg.*.safety_checked==0&&cg.*.sanitize_memory==0&&cg.*.v2_edition==0){
        push[Instr](out,i_movsxd(R_RAX(),R_RAX()));return;
    }
    cg_emit_sext_i32_reg(out,R_RAX());
}
fn cg_width_norm(out:*ArrayList[Instr],ty:[]u8,cg:*Cg) void {
    if(@strEq(cg_norm_type(ty),"i32")){cg_width_sext(out,cg);return;}
    cg_emit_norm_scalar_for_ty(out,ty,R_RAX());
}
fn cg_emit_sext_i32_reg('''),
 ('''                    cg_emit_sext_i32_reg(out, R_RAX());
                    push[Instr](out, i_push(R_RAX()));
                } else if (@strEq(stn, "u32")''','''                    cg_width_sext(out,cg);
                    push[Instr](out, i_push(R_RAX()));
                } else if (@strEq(stn, "u32")'''),
 ('''                    cg_emit_sext_i32_reg(out, R_RAX());
                    push[Instr](out, i_push(R_RAX()));
                } else if (@strEq(ttn, "u32"))''','''                    cg_width_sext(out,cg);
                    push[Instr](out, i_push(R_RAX()));
                } else if (@strEq(ttn, "u32"))'''),
 ('    cg_emit_norm_scalar_for_ty(out, rty, R_RAX());','    cg_width_norm(out,rty,cg);'),
 ('                cg_emit_norm_scalar_for_ty(out, lty, R_RAX());','                cg_width_norm(out,lty,cg);'),
 ('                cg_emit_norm_scalar_for_ty(out, stty, R_RAX());','                cg_width_norm(out,stty,cg);')])
