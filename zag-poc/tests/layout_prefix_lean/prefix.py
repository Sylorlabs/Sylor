from pathlib import Path
import re
np=Path('selfhost/native/ncodegen.zag');lp=Path('selfhost/native/ncodegen_layout.zag')
n,l=np.read_text(),lp.read_text()
def one(s,old,new):
    assert s.count(old)==1,(old,s.count(old))
    return s.replace(old,new,1)
n=one(n,'struct Cg {\n','struct Cg {\n    layout_prefix:*CgLayoutPrefix,\n')
n=one(n,'    let cg: Cg = Cg{\n        .iface_counts = &iface_counts,','''    let layout_prefix:CgLayoutPrefix=CgLayoutPrefix{
        .rows=ArrayList[CgLayoutPrefixRow]{.data=null as *CgLayoutPrefixRow,.len=0,.cap=0},
        .values=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0},.epoch=0,.active=0};
    let lp_ctx:*CgLayoutPrefix=null as *CgLayoutPrefix;
    if(inline_enabled==1){lp_ctx=&layout_prefix;}
    let cg: Cg = Cg{
        .layout_prefix=lp_ctx,
        .iface_counts = &iface_counts,''')
old='if(iface_counts.cap>0){map.free[i32](&iface_counts);}'
n,num=re.subn(r'(?m)^( +)'+re.escape(old),lambda m:m[1]+'cg_lp_release(lp_ctx);\n'+m[0],n)
assert num==2
l=one(l,'fn cg_type_size(cg: *Cg, ty0: []u8) i32 {','''// Speculative compile-local ordinary prefix DAG. Values grow; indices do not.
struct CgLayoutPrefixRow { start:i32, ready:i32, busy:i32 }
struct CgLayoutPrefix { rows:ArrayList[CgLayoutPrefixRow], values:ArrayList[i32], epoch:i64, active:i32 }
fn cg_lp_release(p:*CgLayoutPrefix) void {
    if(p==null as *CgLayoutPrefix){return;}
    if(p.*.rows.cap>0){free[CgLayoutPrefixRow](&p.*.rows);}
    if(p.*.values.cap>0){free[i32](&p.*.values);}
}
fn cg_lp_uncertain(cg:*Cg) void {
    let p:*CgLayoutPrefix=cg.*.layout_prefix;
    if(p!=null as *CgLayoutPrefix){if(p.*.active>0){p.*.epoch=p.*.epoch+1;}}
}
fn cg_lp_known_scalar(ty:[]u8) i32 {
    if(cg_is_word_int_elem(ty)==1||cg_is_float_elem(ty)==1){return 1;}
    if(@strEq(ty,"i8")||@strEq(ty,"u8")||@strEq(ty,"isize")||@strEq(ty,"usize")){return 1;}
    return 0;
}
fn cg_lp_prefix(cg:*Cg,ord:i32,sd:StructDecl,need:i32) i32 {
    if(need==0){return 0;}
    let p:*CgLayoutPrefix=cg.*.layout_prefix;
    if(p.*.rows.len==0){
        p.*.rows=make[CgLayoutPrefixRow](cg.*.decls.len);
        p.*.values=make[i32](16);
        let x:i32=0;
        while(x<cg.*.decls.len){push[CgLayoutPrefixRow](&p.*.rows,CgLayoutPrefixRow{.start=0-1,.ready=0,.busy=0});x=x+1;}
    }
    let start:i32=p.*.rows.data[ord].start;
    let ready:i32=p.*.rows.data[ord].ready;
    if(start>=0&&need<=ready){return p.*.values.data[start+need];}
    if(p.*.rows.data[ord].busy!=0){
        cg_lp_uncertain(cg);
        cg_err(cg,"native: cycle in ordinary by-value layout prefix");
        return 0;
    }
    if(start<0){
        start=p.*.values.len;
        let k:i32=0;
        while(k<=sd.fields.len){push[i32](&p.*.values,0);k=k+1;}
        p.*.rows.data[ord].start=start;
    }
    let old_epoch:i64=p.*.epoch;
    p.*.rows.data[ord].busy=1;
    p.*.active=p.*.active+1;
    let i:i32=ready;
    let off:i32=p.*.values.data[start+ready];
    while(i<need){
        let raw:i32=cg_type_size(cg,sd.fields.data[i].pty);
        let width:i32=cg_round8(raw);
        let next:i32=off+width;
        if(raw<0||width<0||next<off){cg_lp_uncertain(cg);}
        off=next;
        i=i+1;
        // Re-read backing base: child recursion may have grown it.
        p.*.values.data[start+i]=off;
    }
    p.*.active=p.*.active-1;
    p.*.rows.data[ord].busy=0;
    if(p.*.epoch==old_epoch){p.*.rows.data[ord].ready=need;}
    return off;
}
fn cg_type_size(cg: *Cg, ty0: []u8) i32 {''')
a,b=l.index('fn cg_type_size(cg:'),l.index('// True if `ty` is a single-BYTE')
s=l[a:b]
s=one(s,'    if (ty.len == 0) { return 8; }','    if (ty.len == 0) { cg_lp_uncertain(cg); return 8; }')
s=one(s,'                if (sd.repr_c == 1) {','                if (sd.repr_c == 1) {\n                    cg_lp_uncertain(cg);')
s=one(s,'                if (cg_struct_layout_annot(sd, "@repr(packed)") == 1) {','                if (cg_struct_layout_annot(sd, "@repr(packed)") == 1) {\n                    cg_lp_uncertain(cg);')
s=one(s,'''                let total: i32 = 0;
                let i: i32 = 0;
                while (i < len[Param](sd.fields)) {
                    total = total + cg_round8(cg_type_size(cg, get[Param](sd.fields, i).pty));
                    i = i + 1;
                }''','''                let total:i32=0;
                if(cg.*.layout_prefix!=null as *CgLayoutPrefix){
                    total=cg_lp_prefix(cg,sdi,sd,sd.fields.len);
                }else{
                    let i: i32 = 0;
                    while (i < len[Param](sd.fields)) {
                        total = total + cg_round8(cg_type_size(cg, get[Param](sd.fields, i).pty));
                        i = i + 1;
                    }
                }''')
s=one(s,'                let maxp: i32 = 0;','                cg_lp_uncertain(cg);\n                let maxp: i32 = 0;')
s=one(s,'    if (iM > 0) { return (iM + 1) * 8; }\n    return 8;', '''    if (iM > 0) { cg_lp_uncertain(cg); return (iM + 1) * 8; }
    if(cg.*.layout_prefix!=null as *CgLayoutPrefix){
        if(cg.*.layout_prefix.*.active>0&&cg_lp_known_scalar(ty)==0){cg_lp_uncertain(cg);}
    }
    return 8;''')
l=l[:a]+s+l[b:]
a,b=l.index('fn cg_field_offset'),l.index('// True if `ty` names a user struct')
s=l[a:b]
s=one(s,'            let off: i32 = 0;','''            if(cg.*.layout_prefix!=null as *CgLayoutPrefix&&sd.repr_c==0&&cg_struct_layout_annot(sd,"@repr(packed)")==0){
                let k:i32=0;
                while(k<sd.fields.len){
                    if(@strEq(sd.fields.data[k].name,fname)){return cg_lp_prefix(cg,di,sd,k);}
                    k=k+1;
                }
                // No cache entry for a missing field. Preserve legacy work/errors.
            }
            let off: i32 = 0;''')
l=l[:a]+s+l[b:]
np.write_text(n);lp.write_text(l)
