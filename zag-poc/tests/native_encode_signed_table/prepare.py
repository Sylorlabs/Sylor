from pathlib import Path
import sys
here=Path(__file__).resolve().parent
s=(here.parent/'native_encode_linked/probe.syl').read_text()
s=s.replace('@import("linked.syl")','@import("linked.syl")\n@import("rel.syl")\n@import("signed.syl")')
s=s.replace('    return encode_with_labels(p);','    if(mode==3){let t:SignedEncode=signed_trial(p);return t.encoded;}\n    return encode_with_labels(p);')
s=s.replace('if(el_negatives()!=1)','if(el_negatives()!=1||signed_holds()!=1)')
s=s.replace('if(el_equal(a,b.encoded)!=1||el_equal(a,c.encoded)!=1)','let u:SignedEncode=signed_trial(p);\n        if(el_equal(a,b.encoded)!=1||el_equal(a,c.encoded)!=1||el_equal(a,u.encoded)!=1||u.route!=1)')
s=s.replace('build_elf_exec_data(c.encoded.text','build_elf_exec_data(u.encoded.text')
s=s.replace('        return _zag_write_exec(_zag_arg(5),blob.data[0..blob.len]);','        el_print(u.calls);el_print(u.rel);el_print(u.patched);el_print(u.route as i64);\n        return _zag_write_exec(_zag_arg(5),blob.data[0..blob.len]);')
s=s.replace('role>2','role>3')
Path(sys.argv[1]).write_text(s+'\n'+(here/'holds.syl').read_text())
