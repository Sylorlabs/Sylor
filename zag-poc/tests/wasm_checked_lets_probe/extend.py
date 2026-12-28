#!/usr/bin/env python3
"""Apply the immutable-typed-let extension to the exact checked-scalar baseline."""
import argparse,difflib,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("baseline",type=Path);p.add_argument("out",type=Path)
a=p.parse_args()
orig=a.baseline.read_bytes()
h=lambda data:hashlib.sha256(data).hexdigest()
assert h(orig)=="81b7cba7a6e809691d40fee587ebae7160e2c0fc6f05d9a5b7c1a3b084918870"
t=orig.decode()
def rep(s,k,x):
    assert s.count(k)==1,(s.count(k),k)
    return s.replace(k,x)
t=rep(t,"struct WzProof {",'''struct WzBound {
    name:[]u8, ty:[]u8, ssa_slot:i32, declaration:*Node, origin:ZOrigin
}
struct WzProof {''')
t=rep(t,"    defs:ArrayList[ZVal], steps:ArrayList[WzStep], cursor:i32, fuel:i32, ret_slot:i32",
'''    defs:ArrayList[ZVal], steps:ArrayList[WzStep], bindings:ArrayList[WzBound],
    cursor:i32, fuel:i32, ret_slot:i32, verified_lets:i32, alias_lets:i32''')
i=t.index("fn wz_match(")
t=t[:i]+'''fn wz_binding(c:*WzProof,name:[]u8)i32{
    let j:i32=0;
    while(j<c.*.bindings.len){
        if(@strEq(c.*.bindings.data[j].name,name)){return j;}
        j=j+1;
    }
    return 0-1;
}
fn wz_reserved_name(name:[]u8)i32{
    return (name.len==0||@strEq(name,"true")||@strEq(name,"false")||@strEq(name,"null")) as i32;
}
// An early shallow source policy supplies explicit structural refusal
// reasons. It does not resolve expressions, lower source or infer types.
fn wz_source_lets(f:FnDecl)[]u8{
    if(f.body.len<1||f.body.len>9){return "statement-bound";}
    let seen:ArrayList[[]u8]=make[[]u8](14);
    let i:i32=0;
    while(i<f.params.len){push[[]u8](&seen,f.params.data[i].name);i=i+1;}
    i=0;
    while(i<f.body.len-1){
        switch(f.body.data[i].*){
            .let_=>|l|{
                if(l.has_dty!=1){return "local-type-required";}
                if(l.has_init!=1||l.expr==null as *Node){return "local-initializer-required";}
                if(l.is_global!=0||l.calign!=0||l.eff.len!=0){return "local-declaration-metadata";}
                if(wz_type(l.dty)==0){return "local-type-unsupported";}
                if(wz_reserved_name(l.name)==1){return "local-name-reserved";}
                let j:i32=0;
                while(j<seen.len){if(@strEq(seen.data[j],l.name)){return "local-shadowing";}j=j+1;}
                push[[]u8](&seen,l.name);
            }
            else=>{return "body-not-immutable-let-prefix";}
        }
        i=i+1;
    }
    switch(f.body.data[i].*){
        .ret=>|r|{if(r.has_expr!=1){return "value-return-required";}}
        else=>{return "terminal-return-required";}
    }
    return "";
}

'''+t[i:]
lhs='''            let i:i32=0;
            while(i<c.*.tree.params.len){
                if(@strEq(c.*.tree.params.data[i].name,id.name)){return i;}
                i=i+1;
            }'''
rhs='''            let i:i32=wz_binding(c,id.name);
            if(i>=0){
                let b:*WzBound=&c.*.bindings.data[i];
                let slot:i32=b.*.ssa_slot;
                if(slot<0||slot>=c.*.defs.len||b.*.declaration==null as *Node||
                   b.*.origin.complete!=1||b.*.origin.exact!=1||
                   !@strEq(b.*.ty,c.*.defs.data[slot].ty)){return 0-1;}
                return slot;
            }'''
t=rep(t,lhs,rhs)
t=rep(t,
'''               f.tparams.len!=0||f.annots.len!=0||f.caps!=0||f.cap_names.len!=0||
               f.ret_eff.len!=0||f.body.len!=1||f.params.len<1||f.params.len>6||''',
'''               f.tparams.len!=0||f.annots.len!=0||f.caps!=0||f.cap_names.len!=0||
               f.ret_eff.len!=0||f.body.len<1||f.body.len>9||f.params.len<1||f.params.len>6||''')
t=rep(t,
'''        push[ZVal](&c.*.defs,v);
        i=i+1;
    }
    let stmt:*Node=c.*.tree.body.data[0];''',
'''        push[ZVal](&c.*.defs,v);
        push[WzBound](&c.*.bindings,WzBound{.name=a.*.name,.ty=a.*.pty,.ssa_slot=i,
            .declaration=owner,.origin=c.*.ir.origin});
        i=i+1;
    }
    i=0;
    while(i<c.*.tree.body.len-1){
        let decl:*Node=c.*.tree.body.data[i];
        let origin:ZOrigin=zir_node_origin(c.*.origins,decl);
        if(wz_origin(c,decl,origin)==0){return 18;}
        switch(decl.*){
            .let_=>|l|{
                if(l.has_dty!=1||l.has_init!=1||l.is_global!=0||l.calign!=0||
                   l.eff.len!=0||wz_type(l.dty)==0||wz_reserved_name(l.name)==1||
                   wz_binding(c,l.name)>=0){return 19;}
                let started:i32=c.*.steps.len;
                let slot:i32=wz_match(c,l.expr,0);
                if(slot<0){return 20;}
                if(!@strEq(c.*.defs.data[slot].ty,l.dty)){return 21;}
                // The producer aliases an immutable let to its initializer.
                // Do not invent a definition or expose a declaration before
                // matching the initializer's exact pre-declaration SSA uses.
                push[WzBound](&c.*.bindings,WzBound{.name=l.name,.ty=l.dty,.ssa_slot=slot,
                    .declaration=decl,.origin=origin});
                c.*.verified_lets=c.*.verified_lets+1;
                if(c.*.steps.len==started){c.*.alias_lets=c.*.alias_lets+1;}
            }
            else=>{return 19;}
        }
        i=i+1;
    }
    let stmt:*Node=c.*.tree.body.data[i];''')
t=rep(t,'''    if(@strEq(kind,"wrong-return"))''','''    if(@strEq(kind,"rebind-local")){second.*.operands.data[0]=f.*.params.data[0];return 1;}
    if(@strEq(kind,"wrong-return"))''')
t=rep(t,'''    if(zt_check_expressions(u.decls)!=0)''','''    switch(u.decls.data[0].*){
        .fn_decl=>|f|{
            let reason:[]u8=wz_source_lets(f);
            if(reason.len!=0){_zag_eprintln(_zag_str_concat("checked-scalar: ",reason));return 23;}
        }
        else=>{return 20;}
    }
    if(zt_check_expressions(u.decls)!=0)''')
t=rep(t,'''    if(argc==4&&wz_mutate(&auth,_zag_arg(3))==0){return 5;}
    let c:WzProof=WzProof{.defs=make[ZVal](24),.steps=make[WzStep](16),.origins=u.origins,
        .source_len=src.len,.cursor=0,.fuel=35,.ret_slot=0-1};''',
'''    let report:i32=0;
    if(argc==4&&@strEq(_zag_arg(3),"report")){report=1;}
    if(argc==4&&report==0&&wz_mutate(&auth,_zag_arg(3))==0){return 5;}
    let c:WzProof=WzProof{.defs=make[ZVal](24),.steps=make[WzStep](16),.origins=u.origins,
        .bindings=make[WzBound](14),.source_len=src.len,.cursor=0,.fuel=35,.ret_slot=0-1,
        .verified_lets=0,.alias_lets=0};''')
t=rep(t,'''        _zag_eprintln(_zag_str_concat("checked-scalar: refusal ",_zag_i64_to_str(res as i64)));''',
'''        let reason:[]u8="";
        if(res==18){reason="local-origin-unverified";}
        else if(res==19){reason="local-declaration-unverified";}
        else if(res==20){reason="local-initializer-ssa-mismatch";}
        else if(res==21){reason="local-initializer-type-mismatch";}
        if(reason.len>0){_zag_eprintln(_zag_str_concat("checked-scalar: ",reason));}
        else{_zag_eprintln(_zag_str_concat("checked-scalar: refusal ",_zag_i64_to_str(res as i64)));}''')
t=rep(t,"    let bytes:ArrayList[u8]=wz_emit(&c);",
'''    if(report==1){
        let msg:[]u8=_zag_str_concat("WZ_LETS|",_zag_i64_to_str(c.verified_lets as i64));
        msg=_zag_str_concat(msg,_zag_str_concat("|",_zag_i64_to_str(c.alias_lets as i64)));
        msg=_zag_str_concat(msg,_zag_str_concat("|",_zag_i64_to_str(c.steps.len as i64)));
        _zag_eprintln(msg);
    }
    let bytes:ArrayList[u8]=wz_emit(&c);''')
assert not a.out.exists()
a.out.write_text(t)
patch="".join(difflib.unified_diff(orig.decode().splitlines(keepends=True),t.splitlines(keepends=True),
        fromfile="a/checked-scalar/driver.syl",tofile="b/checked-lets/driver.syl"))
a.out.with_name("immutable-lets.patch").write_text(patch)
print(h(t.encode()),"driver.syl")
