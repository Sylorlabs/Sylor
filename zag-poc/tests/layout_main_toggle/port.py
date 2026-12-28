from pathlib import Path
import hashlib,sys,re
P=Path(sys.argv[1]); np=Path('selfhost/native/ncodegen.syl'); lp=Path('selfhost/native/ncodegen_layout.syl')
n,l=np.read_text(),lp.read_text()
def one(s,o,v):
 assert s.count(o)==1,(o,s.count(o)); return s.replace(o,v,1)
marker='fn cg_type_size(cg: *Cg, ty0: []u8) i32 {'
helpers=(P/'prefix-helpers.syl.txt').read_text()
n=one(n,'struct Cg {\n','struct Cg {\n    layout_prefix:*CgLayoutPrefix,\n')
head='fn lower_program_mode_cpu(decls0in: ArrayList[*Node], errout: *i32, dataout: *ArrayList[u8], dynamic_mode: i32,allow_popcnt:i32,allow_bmi1:i32,allow_avx2:i32,safety_checked:i32,sanitize_memory:i32,v2_edition:i32,object_mode:i32) ArrayList[Instr] {'
new=head.replace('lower_program_mode_cpu(','lower_program_mode_cpu_layout_trial(').replace('object_mode:i32)','object_mode:i32,layout_mode:i32)')
n=one(n,head,head+'''
    return lower_program_mode_cpu_layout_trial(decls0in,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,0);
}
'''+new)
n=one(n,'    let cg: Cg = Cg{\n        .next = rt_base + RT_COUNT(),','''    let lp:CgLayoutPrefix=CgLayoutPrefix{
        .rows=ArrayList[CgLayoutPrefixRow]{.data=null as *CgLayoutPrefixRow,.len=0,.cap=0},
        .values=ArrayList[i32]{.data=null as *i32,.len=0,.cap=0},.epoch=0,.active=0};
    let lp_ctx:*CgLayoutPrefix=null as *CgLayoutPrefix;
    if(layout_mode==1&&dynamic_mode==0&&object_mode==0&&v2_edition==0&&safety_checked==0&&sanitize_memory==0){lp_ctx=&lp;}
    let cg: Cg = Cg{
        .layout_prefix=lp_ctx,
        .next = rt_base + RT_COUNT(),''')
a,b=n.index(new),n.index('\nfn lower_program(',n.index(new))
block,num=re.subn(r'(?m)^( +)cg_release_program_indexes',lambda m:m[1]+'cg_lp_release(lp_ctx);\n'+m[0],n[a:b])
assert num==2
n=n[:a]+block+n[b:]
a=n.index('fn lower_zir_program_mode_cpu_with_route(');b=n.index('\nfn lower_zir_program_mode_cpu(',a)
rh,rb=n[a:b].split('{\n',1)
rnew=rh.replace('lower_zir_program_mode_cpu_with_route(','lower_zir_program_mode_cpu_layout_trial(').replace('route:*i32)','route:*i32,layout_mode:i32)')
rb=one(rb,'return lower_program_mode_cpu(ir.ast_bridge,errout,dataout,dynamic_mode,\n        allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode);','return lower_program_mode_cpu_layout_trial(ir.ast_bridge,errout,dataout,dynamic_mode,\n        allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,layout_mode);')
n=n[:a]+rh+'''{
    return lower_zir_program_mode_cpu_layout_trial(ir,errout,dataout,dynamic_mode,allow_popcnt,allow_bmi1,allow_avx2,safety_checked,sanitize_memory,v2_edition,object_mode,route,0);
}
'''+rnew+'{\n'+rb+n[b:]
a=l.index('fn cg_find_struct(');b=l.index('\n// Field index of',a)
owner=l[a:b].replace('fn cg_find_struct(','fn cg_find_struct_ordinal(',1)
owner=one(owner,'{ out.* = s; return 1; }','{ out.* = s; return di; }')
owner=one(owner,'    return 0;','    return 0 - 1;')
l=l[:a]+owner+'''fn cg_find_struct(cg:*Cg,sname:[]u8,out:*StructDecl) i32 {
    return (cg_find_struct_ordinal(cg,sname,out)>=0) as i32;
}
'''+l[b:]
l=one(l,marker,helpers+marker)
a,b=l.index(marker),l.index('// True if `ty` is a single-BYTE')
s=l[a:b]
s=one(s,'    if (ty.len == 0) { return 8; }','    if (ty.len == 0) { cg_lp_uncertain(cg); return 8; }')
s=one(s,'    if (cg_find_struct(cg, ty, &sd) == 1) {','    let sdi:i32=cg_find_struct_ordinal(cg,ty,&sd);\n    if (sdi>=0) {')
for header in ['        if (sd.repr_c == 1) {','        if (cg_struct_layout_annot(sd, "@repr(packed)") == 1) {']:
 s=one(s,header,header+'\n            cg_lp_uncertain(cg);')
s=one(s,'''        let total: i32 = 0;
        let i: i32 = 0;
        while (i < len[Param](sd.fields)) {
            total = total + cg_round8(cg_type_size(cg, get[Param](sd.fields, i).pty));
            i = i + 1;
        }''','''        let total:i32=0;
        if(cg.*.layout_prefix!=null as *CgLayoutPrefix&&sd.tparams.len==0){
            total=cg_lp_prefix(cg,sdi,sd,sd.fields.len);
        }else{
            if(sd.tparams.len>0){cg_lp_uncertain(cg);}
            let i: i32 = 0;
            while (i < len[Param](sd.fields)) {
                total = total + cg_round8(cg_type_size(cg, get[Param](sd.fields, i).pty));
                i = i + 1;
            }
        }''')
s=one(s,'        let maxp: i32 = 0;','        cg_lp_uncertain(cg);\n        let maxp: i32 = 0;')
s=one(s,'    if (iM > 0) { return (iM + 1) * 8; }\n    return 8;', '''    if (iM > 0) { cg_lp_uncertain(cg); return (iM + 1) * 8; }
    if(cg.*.layout_prefix!=null as *CgLayoutPrefix){
        if(cg.*.layout_prefix.*.active>0&&cg_lp_known_scalar(ty)==0){cg_lp_uncertain(cg);}
    }
    return 8;''')
l=l[:a]+s+l[b:]
a,b=l.index('fn cg_field_offset'),l.index('// True if `ty` names a user struct')
s=one(l[a:b],'    if (cg_find_struct(cg, sname, &sd) == 0) { return 0 - 1; }','''    let di:i32=cg_find_struct_ordinal(cg,sname,&sd);
    if(di<0){return 0 - 1;}
    if(cg.*.layout_prefix!=null as *CgLayoutPrefix&&sd.tparams.len==0&&sd.repr_c==0&&cg_struct_layout_annot(sd,"@repr(packed)")==0){
        let k:i32=0;
        while(k<sd.fields.len){
            if(@strEq(sd.fields.data[k].name,fname)){return cg_lp_prefix(cg,di,sd,k);}
            k=k+1;
        }
    }''')
l=l[:a]+s+l[b:]
q=P/'route.syl'
b=q.read_bytes();assert hashlib.sha256(b).hexdigest()=='a8cc9e2329b512f50fee92d0337e195644e03815f722cd0daa607a87a1cf1d3f'
w=b.decode()
w=one(w,'    if(_zag_argc()!=3){return 1;}','''    if(_zag_argc()!=4){return 1;}
    let mode:[]u8=_zag_arg(3);
    if(!@strEq(mode,"base")&&!@strEq(mode,"memo")){return 1;}
    let layout_mode:i32=@strEq(mode,"memo") as i32;''')
w=one(w,'    let decls:ArrayList[*Node]=unit.decls;','    if(unit.profile!=ModuleProfile.strict){return 2;}\n    let decls:ArrayList[*Node]=unit.decls;')
w=one(w,'lower_zir_program_mode_cpu_with_route(auth,&errors,&data,0,','lower_zir_program_mode_cpu_layout_trial(auth,&errors,&data,0,')
w=one(w,'cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route);','cpu.features.popcnt,cpu.features.bmi1,cpu.features.avx2,0,0,0,0,&route,layout_mode);')
np.write_text(n);lp.write_text(l);Path('selfhost/native/layout_toggle_driver.syl').write_text(w)
