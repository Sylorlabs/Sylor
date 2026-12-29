from hashlib import sha256
from pathlib import Path
import re,sys
src,out=(Path(x) for x in sys.argv[1:3])
raw=src.read_bytes()
assert sha256(raw).hexdigest()=='0e886e6bd43232f6379c980e3d6cd6c9efe9b212ff805adb09129d5e9e93add7',sha256(raw).hexdigest()
s=raw.decode()
a=s.index('    // K_LEA_LBL: lea dst,')
b=s.index('    // ── SSE scalar',a)
block=s[a:b]
block=re.sub(r'    if \(k == K_CALL_EXT\(\)\) \{.*?\n    \}\n','',block,flags=re.S)
block,n=re.subn(r'        let target: i32 = get\[i32\]\(labels, ins\.lbl\);\n','',block);assert n==4,n
block,n=re.subn(r'emit_le\(buf, \(target - \(base_off \+ [567]\)\) as i64, 4\)','emit_le(buf, disp, 4)',block);assert n==4,n
out.write_text('fn signed_rel_emit(buf:*ArrayList[u8],ins:Instr,disp:i64)i32{\n    let k:i32=ins.kind;\n'+block+'    return 1;\n}\n')
