from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def change(old,new):
    global s
    assert s.count(old)==1,old[:100]
    s=s.replace(old,new)
sig='fn cg_lower_call(out: *ArrayList[Instr], c: Call, env: *Env, syms: ArrayList[FnSym], cg: *Cg) void {'
change(sig,sig+'''
    let used:i32=0;
    cg_lower_call_destination(out,c,env,syms,cg,cg_not_found(),0-1,&used);
}
fn cg_lower_call_destination(out: *ArrayList[Instr], c: Call, env: *Env, syms: ArrayList[FnSym], cg: *Cg,dest:i32,target:i32,used:*i32) void {''')
change('''        let res: i32 = cg_slot_scratch_n(env, rnf);
        push[Instr](out, i_lea(R_R10(), R_RBP(), res));   // r10 = sret dest''','''        if(dest!=cg_not_found()&&lbl==target&&dynamic_call==0&&cg.*.object_mode==0&&
            rnf==env.*.sret_words&&@strEq(cg_norm_type(rt),cg_norm_type(env.*.sret_type))){
            push[Instr](out,i_load(R_R10(),R_RBP(),dest));
            used.*=1;
        }else{
            let res:i32=cg_slot_scratch_n(env,rnf);
            push[Instr](out,i_lea(R_R10(),R_RBP(),res));
        }''')
change('''                        cg_lower_expr(out, r.expr, env, syms, cg);   // pushes src base
                        push[Instr](out, i_pop(R_RSI()));            // rsi = src base
                        let k: i32 = 0;
                        while (k < nf) {''','''                        let emitted:i32=0;
                        let used:i32=0;
                        // This probe is invoked only for a generated, frozen root and provider.
                        if(@strEq(_zag_arg(4),"on")&&env.*.defer_exprs.len==0&&
                            env.*.errdefer_exprs.len==0&&env.*.async_task_disps.len==0){
                            switch(r.expr.*){
                                .call=>|c|{
                                    switch(c.callee.*){
                                        .id=>|n|{
                                            let label:i32=cg_find_fn(syms,n.name);
                                            let allowed:i32=((@strEq(cg.*.cur_fn,"forward_utf")&&@strEq(n.name,"utf8_decode_error")&&
                                                @strEq(rty,"Utf8Decode")&&c.args.len==2&&nf==4)||
                                                (@strEq(cg.*.cur_fn,"role")&&@strEq(n.name,"range_item_one_div")&&
                                                @strEq(rty,"RangeNextI64")&&c.args.len==5&&nf==3)) as i32;
                                            if(allowed==1&&label>=0&&c.targs.len==0&&
                                                cg_slot_find(env.*,n.name)==cg_not_found()&&cg_dynamic_index(cg,n.name)<0){
                                                cg_lower_call_destination(out,c,env,syms,cg,sps,label,&used);
                                                emitted=1;
                                                if(used==1){_zag_println(n.name);}
                                            }
                                        }else=>{}
                                    }
                                }else=>{}
                            }
                        }
                        if(emitted==0){cg_lower_expr(out,r.expr,env,syms,cg);}
                        push[Instr](out, i_pop(R_RSI()));
                        let k:i32=0;
                        while (used==0&&k<nf) {''')
p.write_text(s)
