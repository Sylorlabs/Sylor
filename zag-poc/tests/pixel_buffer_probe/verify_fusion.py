"""Reject non-ring helpers, and show real native code follows changed source."""
from pathlib import Path
import random
import subprocess
import sys

emit, here = (Path(x).resolve() for x in sys.argv[1:3])
source = (here/'pixels.zag').read_text()
helpers = '\n'.join(line for line in source.splitlines() if line.startswith(('fn tone(', 'fn contrast(', 'fn custom(')))
assert 'return (v*9+bias)&255;' in helpers
assert 'return (v*v+base*3+17)&255;' in helpers
mutations = {
    'observer': helpers.replace('return (v*v+base*3+17)&255;', 'if(base>127){return v&255;}return (v*v+base)&255;'),
    'division': helpers.replace('v*9+bias','v/9+bias'),
    'duplicate': helpers+'\nfn tone(v:i64,bias:i64)i64{return (v+bias)&255;}',
    'arity': helpers.replace('contrast(v:i64,base:i64)','contrast(v:i64,base:i64,q:i64)'),
    'overflow-bound': helpers.replace('v*9+bias','v*v*v*v+bias'),
}
for tag, text in mutations.items():
    p=Path(f'{tag}.zag')
    p.write_text(text)
    dest=p.with_suffix('.bin')
    result=subprocess.run([emit,dest,'0',p],timeout=15)
    assert result.returncode==2 and not dest.exists(),(tag,result.returncode)

new=Path('alternate.zag')
new.write_text(helpers.replace('v*9+bias','v*5-bias+3').replace('v*v+base*3+17','base*v+23'))
subprocess.run([emit,'alternate.bin','0',new,'regs'],check=True,timeout=15)
# Too many literals or too many simultaneously live scratch registers
# must discard the entire register plan, with the verified memory fallback.
pressure_cases = {
    'literal-pressure': helpers.replace('v*9+bias','v*9+bias+19'),
    'scratch-pressure': helpers.replace('v*(r+7)-seed+131',
                                        '((v+r)+(v+r))+((v+r)+(v+r))'),
}
for tag, text in pressure_cases.items():
    pressure=Path(tag+'.zag')
    pressure.write_text(text)
    fast, slow=Path(tag+'.bin'), Path(tag+'-memory.bin')
    subprocess.run([emit,fast,'0',pressure,'regs'],check=True,timeout=15)
    subprocess.run([emit,slow,'0',pressure],check=True,timeout=15)
    assert fast.read_bytes()==slow.read_bytes(),tag
assert Path('alternate.bin').read_bytes()!=Path('source.bin').read_bytes()
Path('alternate.s').write_text('''.section .note.GNU-stack,"",@progbits
.text
.globl zag_packed
.type zag_packed,@function
zag_packed:
.incbin "alternate.bin"
.size zag_packed,.-zag_packed
''')
subprocess.run(['g++','-O3','-march=x86-64','-static','-Wall','-Wextra','-Werror',
                '-DZAG_PACKED',here/'pixels.cpp','alternate.s','-o','alternate'],check=True)
rng=random.Random(72139)
for n in (16,32,256):
    src=bytearray(rng.randbytes(n*4))
    src[0],src[n]=2,3
    path=Path('alternate.in')
    path.write_bytes(src)
    for stages in (1,2,12,64):
        expected=bytearray(src)
        for i in range(n):
            r,g,b,a=(src[j*n+i] for j in range(4))
            for k in range(stages):
                r,g,b=(r*5-k+3)%256,(r*g+23)%256,(b*(g+7)-a+131)%256
            expected[i],expected[n+i],expected[2*n+i]=r,g,b
        if stages==1:
            # New R=13 but G must use the old R=2. A sequential mutant gives 62.
            assert (expected[0],expected[n])==(13,29)
        subprocess.run(['./alternate',path,'alternate.out',str(stages),'0'],check=True,timeout=15)
        assert Path('alternate.out').read_bytes()==expected,(n,stages)
print(f'PASS {len(mutations)} refused plans, 12 alternate source cases, and simultaneous-update witness')
