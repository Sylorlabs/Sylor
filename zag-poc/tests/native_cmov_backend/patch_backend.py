from pathlib import Path
import sys

root=Path(sys.argv[1])
def replace(name,old,new):
    f=root/(name+".syl")
    s=f.read_text()
    if s.count(old)!=1: raise ValueError(f"{name}: missing/ambiguous exact patch anchor")
    f.write_text(s.replace(old,new))

replace("isa","fn K_SETCC()","fn K_CMOV_RR() i32 { return 159; } // register-only signed/equality CMOV64\nfn K_SETCC()")
replace("isa","fn i_setcc(","fn i_cmov(dst:i32,src:i32,cc:i32) Instr { return ins6(K_CMOV_RR(),dst,src,cc as i64,0,0-1); }\nfn i_setcc(")
replace("x86","    if (k == K_SETCC()) {",'''    if (k == K_CMOV_RR()) {
        if (ins.dst<0 || ins.dst>15 || ins.src<0 || ins.src>15 || ins.imm<0 || ins.imm>5) {
            return 1;
        }
        rex(buf, 1, ext(ins.dst), 0, ext(ins.src));
        eb(buf, 15);
        eb(buf, setcc_op(ins.imm as i32)-80);
        eb(buf, modrm_rr(ins.dst,ins.src));
        return 0;
    }
    if (k == K_SETCC()) {''')
replace("optimize","Within a run only K_SETCC does (the Jcc","Within a run SETCC and CMOV do (the Jcc")
replace("optimize","    if (k == K_SETCC()) { return 1; }","    if (k == K_SETCC() || k == K_CMOV_RR()) { return 1; }")
replace("optimize","    if (k == K_SETCC())    { set[i32](known, ins.dst, 0); return; }",
        "    if (k == K_SETCC() || k == K_CMOV_RR()) { set[i32](known, ins.dst, 0); return; }")
replace("optimize","    if (k == K_SETCC())    { return 0; }",
        "    if (k == K_CMOV_RR()) { return (s==r || d==r) as i32; }\n    if (k == K_SETCC())    { return 0; }")
replace("optimize","    // pure flag/memory/xmm writers", "    if (k == K_CMOV_RR()) { return (ins.dst==R) as i32; }\n    // pure flag/memory/xmm writers")
replace("optimize","    if (k == K_SETCC())   { set[i32](live, d, 0); return; }",
        "    if (k == K_CMOV_RR()) { set[i32](live,d,1); set[i32](live,s,1); return; }\n    if (k == K_SETCC())   { set[i32](live, d, 0); return; }")
replace("regalloc","    if (k == K_SETCC())   { return 1; }","    if (k == K_SETCC() || k == K_CMOV_RR()) { return 1; }")
