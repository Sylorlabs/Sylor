from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
s=s.replace('fn regalloc(prog: ArrayList[Instr]) ArrayList[Instr] {','fn regalloc(prog: ArrayList[Instr]) ArrayList[Instr] { return regalloc_demand(prog,0); }\nfn regalloc_demand(prog: ArrayList[Instr],demand:i32) ArrayList[Instr] {',1)
start=s.index('                let s: i32 = bstart;\n',s.index('// ── collect candidate scalar slots'))
end=s.index('                // ── select eligible slots',start)
legacy=s[start:end]
new=legacy
a=new.index('                    if (ins.kind == K_LOAD()')
z=new.index('                    // x87 load:',a)
new=new[:a]+new[z:]
s=s[:start]+'                if(demand==0){\n'+legacy+'                } else {\n'+new+'                }\n'+s[end:]
start=s.index('                let ci: i32 = 0;\n',s.index('// ── select eligible slots'))
end=s.index('                let k: i32 = len[i32](slots);',start)
legacy=s[start:end]
new='''                let scan:i32=bstart;
                while(scan<bend && len[i32](slots)<ra_pool_size()){
                    let cue:Instr=get[Instr](prog,scan);
                    let candidate:i32=0;
                    if(cue.kind==K_LOAD()&&cue.src==R_RBP()&&cue.disp<0){candidate=1;}
                    if(cue.kind==K_STORE()&&cue.dst==R_RBP()&&cue.disp<0){candidate=1;}
                    if(candidate==1){
                        let d:i32=cue.disp;
                        if((have_lea==0||d<min_lea)&&ra_contains(disq,d)==0&&ra_contains(slots,d)==0){
                            push[i32](&slots,d);push[i32](&regs,ra_pool(len[i32](regs)));
                        }
                    }
                    scan=scan+1;
                }
'''
s=s[:start]+'                if(demand==0){\n'+legacy+'                } else {\n'+new+'                }\n'+s[end:]
p.write_text(s)
# Fuse the existing shape guard with the exact negative x87/min-LEA discovery
# in an independent third mode. A rejected body discards partial metadata.
s=p.read_text()
anchor='// Membership in an i32 list.'
helper='''// Same admission as ra_body_clean; gather only facts required by selection.
fn ra_body_discover(prog:ArrayList[Instr],bstart:i32,bend:i32,disq:*ArrayList[i32],have:*i32,min0:*i32)i32{
    let s:i32=bstart;
    while(s<bend){
        let ins:Instr=get[Instr](prog,s);
        if(ins.kind==K_RET()){return 0;}
        if(ins.kind==K_MOV_RR()&&ins.dst==R_RSP()&&ins.src==R_RBP()){return 0;}
        if(ins.kind==K_PUSH()&&ins.dst==R_RBP()){return 0;}
        if(ra_writes_rbp(ins)==1){return 0;}
        if(ins.kind==K_X87_LOAD()&&ins.src==R_RBP()&&ins.disp<0){
            if(ra_contains(disq.*,ins.disp)==0){push[i32](disq,ins.disp);}
        }
        if(ins.kind==K_X87_STORE()&&ins.dst==R_RBP()&&ins.disp<0){
            if(ra_contains(disq.*,ins.disp)==0){push[i32](disq,ins.disp);}
        }
        if(ins.kind==K_LEA()&&ins.src==R_RBP()){
            if(have.*==0){min0.*=ins.disp;have.*=1;}
            else{if(ins.disp<min0.*){min0.*=ins.disp;}}
        }
        s=s+1;
    }
    return 1;
}
'''
def rep(old,new):
 global s
 assert s.count(old)==1,(old,s.count(old))
 s=s.replace(old,new)
rep(anchor,helper+'\n'+anchor)
rep('            let ok_struct: i32 = 0;', '''            let ok_struct: i32 = 0;
            let fused_disq:ArrayList[i32]=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0};
            let fused_have:i32=0;let fused_min:i32=0;''')
rep('                    if (ra_body_clean(prog, i + 4, epi) == 1) { ok_struct = 1; }','''                    if(demand==2){
                        fused_disq=make[i32](8);
                        ok_struct=ra_body_discover(prog,i+4,epi,&fused_disq,&fused_have,&fused_min);
                    }else{if (ra_body_clean(prog, i + 4, epi) == 1) { ok_struct = 1; }}''')
rep('            if (ok_struct == 0) {\n                // Cannot prove the shape:', '''            if (ok_struct == 0) {
                if(fused_disq.cap>0){free[i32](&fused_disq);}
                // Cannot prove the shape:''')
rep('                let cands: ArrayList[i32] = make[i32](8);','''                let cands:ArrayList[i32]=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0};
                if(demand==0){cands=make[i32](8);}''')
rep('                let disq: ArrayList[i32] = make[i32](8);\n                let have_lea: i32 = 0;\n                let min_lea: i32 = 0;', '''                let disq:ArrayList[i32]=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0};
                if(demand==2){disq=fused_disq;}else{disq=make[i32](8);}
                let have_lea: i32 = fused_have;
                let min_lea: i32 = fused_min;''')
# Change the alternate first discovery scan only (not the selection else).
rep('                } else {\n                let s: i32 = bstart;', '                } else { if(demand==1){\n                let s: i32 = bstart;')
rep('                }\n                // ── select eligible slots','                }}\n                // ── select eligible slots')
rep('                free[i32](&cands);','                if(cands.cap>0){free[i32](&cands);}')
p.write_text(s)
