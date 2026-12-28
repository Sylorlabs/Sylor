from pathlib import Path
import re
nr=Path('selfhost/native/ncodegen.zag')
lr=Path('selfhost/native/ncodegen_layout.zag')
n,l=nr.read_text(),lr.read_text()
def unique(s,old,new):
 assert s.count(old)==1,(old,s.count(old))
 return s.replace(old,new,1)
n=unique(n,'struct Cg {\n','struct Cg {\n    layout_shadow_rows: ArrayList[LayoutShadowRow],\n    layout_shadow_depth: i32,\n')
n=unique(n,'    let cg: Cg = Cg{\n        .iface_counts = &iface_counts,','''    let layout_shadow_rows:ArrayList[LayoutShadowRow]=make[LayoutShadowRow](decls.len);
    let ls_init:i32=0;
    while(ls_init<decls.len){
        push[LayoutShadowRow](&layout_shadow_rows,LayoutShadowRow{.oc=0,.oe=0,.sc=0,.se=0,.nc=0,.ne=0,.hi=0,.mc=0,.me=0});
        ls_init=ls_init+1;
    }
    let cg: Cg = Cg{
        .layout_shadow_rows=layout_shadow_rows,.layout_shadow_depth=0,
        .iface_counts = &iface_counts,''')
old='if(iface_counts.cap>0){map.free[i32](&iface_counts);}'
assert n.count(old)==2
n, count=re.subn(r'(?m)^( +)'+re.escape(old),lambda m:m[1]+'cg_layout_shadow_report(&cg);\n'+m[1]+'free[LayoutShadowRow](&layout_shadow_rows);\n'+m[0],n)
assert count==2
l=unique(l,'fn cg_type_size(cg: *Cg, ty0: []u8) i32 {','''// Observational only. No query answer or codegen decision uses this state.
struct LayoutShadowRow { oc:i64, oe:i64, sc:i64, se:i64, nc:i64, ne:i64, hi:i64, mc:i64, me:i64 }
struct LayoutShadowHeader { tag:i64, ord:i64, fields:i64, nlen:i64, olen:i64 }
fn cg_layout_shadow_note(cg:*Cg,ord:i32,kind:i32,width:i32) void {
    let rr:*LayoutShadowRow=&cg.*.layout_shadow_rows.data[ord];
    let w:i64=width as i64;
    if(kind==1){rr.*.oc=rr.*.oc+1;rr.*.oe=rr.*.oe+w;}
    if(kind==2){
        rr.*.sc=rr.*.sc+1;rr.*.se=rr.*.se+w;
        if(cg.*.layout_shadow_depth>1){rr.*.nc=rr.*.nc+1;rr.*.ne=rr.*.ne+w;}
    }
    if(kind==3){rr.*.mc=rr.*.mc+1;rr.*.me=rr.*.me+w;return;}
    if(w>rr.*.hi){rr.*.hi=w;}
}
fn cg_layout_shadow_report(cg:*Cg) void {
    let i:i32=0;
    while(i<cg.*.layout_shadow_rows.len){
        let rr:*LayoutShadowRow=&cg.*.layout_shadow_rows.data[i];
        if(rr.*.oc+rr.*.sc+rr.*.mc>0){
            switch(cg.*.decls.data[i].*){
                .struct_=>|sd|{
                    let hdr:LayoutShadowHeader=LayoutShadowHeader{.tag=203240501,.ord=i as i64,.fields=sd.fields.len as i64,.nlen=sd.name.len as i64,.olen=sd.origin.len as i64};
                    _zag_raw_syscall(1,2,(&hdr) as i64,40,0,0,0);
                    _zag_raw_syscall(1,2,rr as i64,72,0,0,0);
                    _zag_raw_syscall(1,2,_zag_slice_ptr(sd.name) as i64,sd.name.len as i64,0,0,0);
                    _zag_raw_syscall(1,2,_zag_slice_ptr(sd.origin) as i64,sd.origin.len as i64,0,0,0);
                }
                else=>{}
            }
        }
        i=i+1;
    }
}
fn cg_type_size(cg:*Cg,ty0:[]u8) i32 {
    cg.*.layout_shadow_depth=cg.*.layout_shadow_depth+1;
    let sz:i32=cg_type_size_observed_legacy(cg,ty0);
    cg.*.layout_shadow_depth=cg.*.layout_shadow_depth-1;
    return sz;
}
fn cg_type_size_observed_legacy(cg: *Cg, ty0: []u8) i32 {''')
a,b=l.index('fn cg_type_size_observed_legacy'),l.index('// True if `ty` is a single-BYTE')
size=l[a:b]
size=unique(size,'                let total: i32 = 0;','                cg_layout_shadow_note(cg,sdi,2,sd.fields.len);\n                let total: i32 = 0;')
l=l[:a]+size+l[b:]
a,b=l.index('fn cg_field_offset'),l.index('// True if `ty` names a user struct')
off=l[a:b]
off=unique(off,'            let off: i32 = 0;','            let shadow_ordinary:i32=(sd.repr_c==0&&cg_struct_layout_annot(sd,"@repr(packed)")==0) as i32;\n            let off: i32 = 0;')
off=unique(off,'                if (@strEq(p.name, fname)) { return off; }','                if (@strEq(p.name, fname)) { if(shadow_ordinary==1){cg_layout_shadow_note(cg,di,1,i);} return off; }')
off=unique(off,'                i = i + 1;\n            }','                i = i + 1;\n            }\n            if(shadow_ordinary==1){cg_layout_shadow_note(cg,di,3,i);}')
l=l[:a]+off+l[b:]
nr.write_text(n); lr.write_text(l)
