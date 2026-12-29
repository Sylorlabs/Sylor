from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys

pin="b287e04fe118595f577f877fae29f70bb87a8133"
provider_hash="0e329a0ea32cfe6a85311858fe6d34e039124cc64eb7edebcca76f8832b758d2"
seed_hash="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
here=Path(__file__).resolve().parent
repo,work=map(lambda p:Path(p).resolve(),sys.argv[1:3])
def sha(raw):return sha256(raw).hexdigest()
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
root=Path(subprocess.check_output(['git','-C',repo,'rev-parse','--show-toplevel'],text=True).strip())
assert subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()==pin
subprocess.run(['git','-C',root,'diff','--quiet','HEAD','--'],check=True)
seed=repo/'znc'
assert sha(seed.read_bytes())==seed_hash
work.mkdir()
archive=subprocess.check_output(['git','-C',root,'archive',pin,'zag-poc/std','zag-poc/selfhost'])
subprocess.run(['tar','-x','-C',work],input=archive,check=True)
work=work/'zag-poc'
source=work/'selfhost/native/elf.syl'
raw=source.read_bytes()
assert sha(raw)==provider_hash
origin="fn build_elf_exec_data(text: ArrayList[u8], entry_off: i32, data: ArrayList[u8]) ArrayList[u8] {"
close="    // At this point exactly HDRS3() (232) bytes have been written."
s=raw.decode()
assert s.count(origin)==1 and s.count(close)==1
s=s[s.index(origin):s.index(close)]
s=replace(s,origin,origin.replace('build_elf_exec_data','make_image_header'))
s=replace(s,'make[u8](192 + text.len + (pad as i32) + data.len)','make[u8](HDRS3() as i32)')
s += '    return buf;\n}\n'
src=replace((here/'plan.syl').read_text(),'@HEADER@',s)
(work/'selfhost/native/ec_image_plan.syl').write_text(src)
if len(sys.argv)>3:os.sched_setaffinity(0,{int(sys.argv[3])})
subprocess.run([seed,'build','selfhost/native/ec_image_plan.syl','--strict','--no-analyze','--no-zagd',
                '--no-foreground-cache','-o','ec-image'],cwd=work,check=True,timeout=90)
