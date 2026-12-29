from pathlib import Path
from hashlib import sha256
import subprocess,sys
here=Path(__file__).resolve().parent
dest=Path(sys.argv[1])
signed=here.parent/'native_encode_signed_table'
linked=here.parent/'native_encode_linked'
for src in (signed/'signed.syl',linked/'linked.syl',linked.parent/'native_encode_once/encode_once.syl',
            here/'selection.syl'):
    (dest/src.name).write_bytes(src.read_bytes())
subprocess.run([sys.executable,signed/'extract.py',dest/'x86.syl',dest/'rel.syl'],check=True)
znc=dest/'znc.syl'
assert sha256(znc.read_bytes()).hexdigest()=="63bcf8026b4987ad66de5013d4443a40d09473612f469a965c9fb4e702dbe23f"
assert sha256((dest/"elf.syl").read_bytes()).hexdigest()=="0e329a0ea32cfe6a85311858fe6d34e039124cc64eb7edebcca76f8832b758d2"
raw=znc.read_text()
start=raw.index('fn znc_vector_zero_width()')
end=raw.index('fn znc_authority_with_module(',start)
(dest/'encode_publication_probe.syl').write_text((here/'driver.syl').read_text()+'\n'+raw[start:end])
(dest/'encode_captured_probe.syl').write_text((here/'captured_driver.syl').read_text()+'\n'+raw[start:end])
# A proposed CLI patch is emitted separately. Never used to build the focused driver.
imports='@import("selection.syl")\n@import("signed.syl")\n@import("rel.syl")\n@import("encode_once.syl")\n@import("linked.syl")\n'
mark='else{code=encode(opt);}free[Instr](&prog);'
assert raw.count(mark)==1
replacement='''else{
        let research:i32=(has_flag("--research-signed-encoder")==1&&
            has_flag("--no-zagd")==1&&has_flag("--no-foreground-cache")==1&&
            unit.profile==ModuleProfile.strict&&v2_edition==0&&dynamic_mode==0&&
            needed_libs.len==0&&link_libs.len==0&&extern_syms.len==0&&
            build_evidence.enabled==0&&foreground_transform==0&&safety_checked==0&&sanitize_memory==0&&
            has_flag("--debug")==0&&has_flag("--hot")==0) as i32;
        let route:i32=0;
        code=signed_executable_code(opt,research,&route);
        if(route<0){_zag_eprintln("znc: research encoder rejected instruction extent");return 1;}
        if(research==1){_zag_println(_zag_str_concat("znc research encoder route=",_zag_i64_to_str(route as i64)));}
    }free[Instr](&prog);'''
(dest/'znc_research_unbuilt.syl').write_text(imports+raw.replace(mark,replacement))
