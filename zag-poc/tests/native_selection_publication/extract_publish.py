"""Extract the exact Linux publisher and its small helper set."""
from pathlib import Path
import re
import sys

root=Path(sys.argv[1])
wanted=("fc_cstring","fc_unlink","fc_temp_path","fc_u32_at","znc_host_is_macos","znc_path_absent_nofollow",
        "znc_write_new_staging_mode","znc_publish_new_file_mode")
index={}
for name in ("foreground_cache.syl","znc.syl"):
    text=(root/name).read_text()
    h=list(re.finditer(r"(?m)^fn\s+(\w+)\s*\(",text))
    for i,m in enumerate(h):
        if m[1] in wanted:
            assert m[1] not in index
            index[m[1]]=text[m.start():h[i+1].start() if i+1<len(h) else len(text)]
assert index.keys()==set(wanted)
# The unused Darwin arms are linker shims and cannot succeed here. On Linux
# the probe checks the real host predicate first and never enters them.
preamble='''@import("std/list.syl")
fn znc_command_path(a:[]u8)[]u8{return a;}
fn znc_shell_quote(a:[]u8)[]u8{return a;}
fn znc_macos_publish_new_file(a:[]u8,b:[]u8)i32{return 0;}
'''
Path(sys.argv[2]).write_text(preamble+"\n".join(index[n] for n in wanted))
