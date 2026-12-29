from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
here=Path(__file__).resolve().parent
pin="b287e04fe118595f577f877fae29f70bb87a8133"
repo,work=map(lambda p:Path(p).resolve(),sys.argv[1:3])
seed=repo/'znc'
assert sha256(seed.read_bytes()).hexdigest()=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
root=Path(subprocess.check_output(['git','-C',repo,'rev-parse','--show-toplevel'],text=True).strip())
work.mkdir()
raw=subprocess.check_output(['git','-C',root,'archive',pin,'zag-poc/std','zag-poc/selfhost'])
subprocess.run(['tar','-x','-C',work],input=raw,check=True)
work=work/'zag-poc';native=work/'selfhost/native'
def load(name,h):
    b=(native/name).read_bytes();assert sha256(b).hexdigest()==h
    return b.decode()
x=load('x86.syl','0e886e6bd43232f6379c980e3d6cd6c9efe9b212ff805adb09129d5e9e93add7')
e=load('elf.syl','0e329a0ea32cfe6a85311858fe6d34e039124cc64eb7edebcca76f8832b758d2')
def part(s,a,b):
    assert s.count(a)==1 and s.count(b)==1
    return s[s.index(a):s.index(b)]
p=part(x,'fn encode_with_labels_mode(', '// ── pass 2: emit final bytes with resolved labels').split('{',1)[1]
line='        errs = errs + encode_one_mode(&scratch, ins1, labels, here, driver_mode);'
assert p.count(line)==1
p=p.replace(line,line+"""
        if((ins1.kind!=K_LABEL()&&scratch.len<=here)||
           (ins1.kind==K_LABEL()&&scratch.len!=here)||scratch.len>4194304){errs=errs+1;}
""".rstrip())
body=part(e,'fn build_elf_exec_data(', '// Like write_elf_exec_data but appends lib_text')
header=part(body,'    // ── ELF64 header','    // At this point exactly HDRS3()')
tail=part(body,'    // ── zero pad','    return buf;')
s=(here/'destination.syl').read_text()
for a,b in (('@PASS1@',p),('@HEADERS@',header),('@TAIL@',tail)):
    assert s.count(a)==1;s=s.replace(a,b)
assert body.count('make[u8](192 + text.len + (pad as i32) + data.len)')==1
assert body.count('fn build_elf_exec_data(')==1
corrected=body.replace('fn build_elf_exec_data(', 'fn dex_corrected_copy(').replace(
    'make[u8](192 + text.len + (pad as i32) + data.len)',
    'make[u8]((data_file_off + dlen) as i32)')
(native/'destination_control.syl').write_text('@import("elf.syl")\n'+corrected)
(native/'destination_gen.syl').write_text(s)
(native/'dex_probe.syl').write_bytes((here/'probe.syl').read_bytes())
if len(sys.argv)>3:os.sched_setaffinity(0,{int(sys.argv[3])})
subprocess.run([seed,'build','selfhost/native/dex_probe.syl','--strict','--no-analyze','--no-zagd',
                '--no-foreground-cache','-o','dex-probe'],cwd=work,check=True,timeout=100)
