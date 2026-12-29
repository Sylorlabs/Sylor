from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
here=Path(__file__).resolve().parent
pin="b287e04fe118595f577f877fae29f70bb87a8133"
repo,work=map(lambda p:Path(p).resolve(),sys.argv[1:3])
sha=lambda raw:sha256(raw).hexdigest()
seed=repo/'znc'
assert sha(seed.read_bytes())=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
root=Path(subprocess.check_output(['git','-C',repo,'rev-parse','--show-toplevel'],text=True).strip())
work.mkdir()
raw=subprocess.check_output(['git','-C',root,'archive',pin,'zag-poc/std','zag-poc/selfhost'])
subprocess.run(['tar','-x','-C',work],input=raw,check=True)
work=work/'zag-poc';native=work/'selfhost/native'
raw=(native/'elf_arm64.syl').read_bytes()
assert sha(raw)=="ef30cea035828a86953e11408a678a7b62353b716ee808fac58351786045487b"
txt=raw.decode(); start='fn build_elf_arm64_data('; end='// ── object mode (ET_REL)'
assert txt.count(start)==1 and txt.count(end)==1
body=txt[txt.index(start):txt.index(end)]
reserve='make[u8](192 + text.len + (pad as i32) + data.len)'
assert body.count(reserve)==1
body=body.replace(start,'fn arm_reserve_exact(').replace(reserve,'make[u8]((data_file_off + dlen) as i32)')
probe=(here/'witness.syl').read_text()
assert probe.count('@CORRECTED@')==1
(native/'arm_reserve_witness.syl').write_text(probe.replace('@CORRECTED@',body))
if len(sys.argv)>3:os.sched_setaffinity(0,{int(sys.argv[3])})
subprocess.run([seed,'build','selfhost/native/arm_reserve_witness.syl','--strict','--no-cache',
                '--no-analyze','--no-zagd','-o','arm-reserve'],cwd=work,check=True,timeout=90)
