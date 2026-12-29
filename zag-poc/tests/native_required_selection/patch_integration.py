from pathlib import Path
import sys

d=Path(sys.argv[1])
def rewrite(path,changes):
    p=d/path
    s=p.read_text()
    for old,new in changes:
        if path=="znc.syl" and old.startswith("    let published:i32="):
            boundary=s.index("\nfn main() i32 {")
            pre,tail=s[:boundary],s[boundary:]
            if tail.count(old)!=1:
                raise ValueError("unverified main-only publication anchor")
            s=pre+tail.replace(old,new)
        else:
            if s.count(old)!=1:
                raise ValueError(f"unverified anchor {path}: {old[:72]}")
            s=s.replace(old,new)
    p.write_text(s)

ncode=d/"ncodegen.syl"
s=ncode.read_text()
line=next(x for x in s.splitlines() if x.startswith("@import("))
rewrite("ncodegen.syl", [(line,line+'\n@import("zir_select.syl")'),
    ("fn lower_zir_scalar_program(ir:ZirAuthority,dataout:*ArrayList[u8],route:*i32)ArrayList[Instr]{",
     """fn lower_zir_scalar_program_mode(ir:ZirAuthority,dataout:*ArrayList[u8],route:*i32,
        select_label:i32,select_class:i32)ArrayList[Instr]{"""),
    ("    i=0;while(i<ir.module.funcs.len){zir_native_emit_fn(&out,ir.module.funcs.data[i],i+1,fs,div0_lbl,&next);i=i+1;}",
     """    i=0;while(i<ir.module.funcs.len){
        if(select_label==i+1){zsel_emit(&out,i+1,select_class);}
        else{zir_native_emit_fn(&out,ir.module.funcs.data[i],i+1,fs,div0_lbl,&next);}
        i=i+1;
    }"""),
    ("// Production entry: foreground compilation must construct and verify Sylor IR",
     """fn lower_zir_scalar_program(ir:ZirAuthority,dataout:*ArrayList[u8],route:*i32)ArrayList[Instr]{
    return lower_zir_scalar_program_mode(ir,dataout,route,0,0);
}
fn lower_zir_required_select(ir:ZirAuthority,class:i32,data:*ArrayList[u8],label:*i32)ArrayList[Instr]{
    label.*=0;
    if(ir.valid!=1||ir.verify_errors!=0||ir.coverage_complete!=1||ir.coverage_errors!=0||
       ir.origin_complete!=1||ir.origin_exact!=1||ir.module.coverage_complete!=1||
       ir.module.coverage_errors!=0||ir.module.origin_complete!=1||ir.module.origin_exact!=1||
       ir.transform_count!=0||!@strEq(ir.transform_status,"verified_no_transform")||
       (class!=1&&class!=2)||zir_native_subset_supported(ir)!=1){return make[Instr](1);}
    let found:i32=0;let count:i32=0;let i:i32=0;
    while(i<ir.module.funcs.len){
        let f:ZFunc=ir.module.funcs.data[i];
        if(@strEq(f.origin.module,"<root>")&&zsel_classify(f)==class){found=i+1;count=count+1;}
        i=i+1;
    }
    if(count!=1){return make[Instr](1);}
    let route:i32=0;
    let out:ArrayList[Instr]=lower_zir_scalar_program_mode(ir,data,&route,found,class);
    if(route==1){label.*=found;}
    return out;
}

// Production entry: foreground compilation must construct and verify Sylor IR"""),
])
driver=d/"znc.syl"
imp=next(x for x in driver.read_text().splitlines() if x.startswith('@import("ncodegen.syl")'))
rewrite("znc.syl", [(imp,imp+'\n@import("zir_select_publish.syl")'),
    ('fn znc_publish_new_file(output:[]u8,text:[]u8)i32 {',
     '''fn znc_publish_new_file(output:[]u8,text:[]u8)i32 {
    return znc_publish_new_file_mode(output,text,384);
}
fn znc_publish_new_file_mode(output:[]u8,text:[]u8,mode:i64)i32 {'''),
    ('if(znc_path_absent_nofollow(temp)==0||znc_write_new_staging(temp,text)==0)',
     'if(znc_path_absent_nofollow(temp)==0||znc_write_new_staging_mode(temp,text,mode)==0)'),
    ('    znc_cache_version_check(znc_project_root(dir_of(path)));\n    if(znc_build_evidence_requested()==0&&znc_zagd_ensure(znc_project_root(dir_of(path)),path,"source")!=0){return 1;}',
     '''    if(want_select==0){
        znc_cache_version_check(znc_project_root(dir_of(path)));
        if(znc_build_evidence_requested()==0&&znc_zagd_ensure(znc_project_root(dir_of(path)),path,"source")!=0){return 1;}
    }'''),
    ('    let published:i32=znc_publish_semantics(path,src,unit,decls,eff);\n    znc_maybe_regular_advisory(path,unit,published);',
     '''    let published:i32=0;
    if(want_select==0){
        published=znc_publish_semantics(path,src,unit,decls,eff);
        znc_maybe_regular_advisory(path,unit,published);
    }'''),
    ('    let cmd: []u8 = _zag_arg(1);\n    if (@strEq(cmd, "help")',
     '''    let cmd: []u8 = _zag_arg(1);
    let want_select:i32=zsel_cli_request();
    if(want_select<0){
        _zag_eprintln("znc: use build SOURCE -o OUTPUT --require-signed-rank|--require-signed-clamp");return 1;
    }
    if (@strEq(cmd, "help")'''),
    ('    let ctarget: []u8 = compat_target();\n    if ((has_flag("--safety=checked")',
     '''    let ctarget: []u8 = compat_target();
    if(want_select!=0&&(gtarget.len>0||ctarget.len>0||gfx1010_target()==1||wasm_target()==1||
       macos_arm64_target()==1||arm64_target()==1||i686_target()==1)){
        _zag_eprintln("znc: required signed selection needs the Linux x86-64 executable route");return 1;
    }
    if ((has_flag("--safety=checked")'''),
    ('    // Auto-vectorize the verified IR before anything downstream can read it, so',
     '''    if(want_select!=0){
        if(unit.profile==ModuleProfile.script||v2_edition==1||safety_checked==1||sanitize_memory==1||
           x86_object_mode==1||dynamic_mode==1||foreground_transform==1||build_evidence.enabled==1||
           link_libs.len!=0||extern_syms.len!=0||needed_libs.len!=0){
            _zag_eprintln("znc: required signed selection needs a regular closed native unit");return 1;
        }
        let choice:i32=0;let selected_data:ArrayList[u8]=make[u8](16);
        let selected_prog:ArrayList[Instr]=lower_zir_required_select(zir_authority,want_select,&selected_data,&choice);
        if(choice==0){_zag_eprintln("znc: expected exactly one eligible root function; no artifact written");return 1;}
        let vec_ok:i32=1;
        let staged:ArrayList[Instr]=znc_machine_vector_stage(selected_prog,znc_vectorize_target(selected_cpu.features),&vec_ok);
        free[Instr](&selected_prog);
        if(vec_ok!=1){_zag_eprintln("znc: required signed selection failed machine staging");return 1;}
        let image:ArrayList[u8]=zsel_checked_image(staged,selected_data,choice,want_select);
        free[Instr](&staged);free[u8](&selected_data);
        if(image.len==0){_zag_eprintln("znc: required selection not consumed by checked encoding");return 1;}
        let out_select:[]u8=_zag_arg(4);
        if(znc_host_is_macos()==1||znc_publish_new_file_mode(out_select,image.data[0..image.len],448)!=1){
            _zag_eprintln("znc: required selection output must be a new Linux executable");return 1;
        }
        let rc_select:i32=zsel_report_image(out_select,image,want_select);
        free[u8](&image);return rc_select;
    }
    // Auto-vectorize the verified IR before anything downstream can read it, so'''),
])
