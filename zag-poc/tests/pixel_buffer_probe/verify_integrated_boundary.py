"""End-to-end fixture route: no packed output from unverified caller bytes."""
from hashlib import sha256
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
root=here.parents[1]
driver, emitter = [Path(x).resolve() for x in sys.argv[1:3]]
pattern=rb'(?m)^(fn (?:tone|contrast|custom)\([^\n{}]*\)i64\{return )[^;\n{}]+(;\})$'
contract=(here/'caller-contract.txt').read_bytes()
original=(here/'pixels.zag').read_text()
changed=original.replace('v*9+bias','v*5-bias+3').replace('v*v+base*3+17','base*v+23')
swapped=original.replace('tone(r,k)','tone(k,r)')
sequential=original.replace('            let gg:i64=contrast(g,r);',
                              '            r=rr;\n            let gg:i64=contrast(g,r);')
assert all(x!=original for x in (changed,swapped,sequential))
# These are the tracked, transitive local imports of this fixture.
deps={
    'list.zag':'a9325ac387ca3aac79400e85712e61bfda2f60e0b802f4c82b3f068303a08421',
    'rt.zag':'17a39cae34dd3f003b3417520e7ae1ba6c68cae94336ad345aa7292be6fe825e',
}

def admit(path, dependency_lock):
    data=path.read_bytes()
    body,count=re.subn(pattern,rb'\1<verified-body>\2',data)
    return (path.resolve().parent==here and count==3 and body==contract and
            all(sha256((root/'std'/n).read_bytes()).hexdigest()==h
                for n,h in dependency_lock.items()))

def source_build(source, tag, out):
    with tempfile.NamedTemporaryFile(dir=here,suffix='.zag') as f:
        path=Path(f.name)
        path.write_text(source)
        scalar=out/(tag+'-scalar')
        subprocess.run([driver,path,scalar,'owned'],check=True,timeout=90,cwd=here)
        if not admit(path,deps):
            return scalar,None
        assert not admit(path,{**deps,'list.zag':'0'*64})
        packed=out/(tag+'-packed')
        binary=out/(tag+'.bin')
        built=subprocess.run([emitter,binary,'0',path,'regs'],timeout=90,capture_output=True)
        if built.returncode==2:
            assert not binary.exists()
            return scalar,None
        built.check_returncode()
        asm=out/(tag+'.s')
        asm.write_text(f'''.section .note.GNU-stack,"",@progbits
.text
.globl zag_packed
.type zag_packed,@function
zag_packed:
.incbin "{binary}"
.size zag_packed,.-zag_packed
''')
        subprocess.run(['g++','-O3','-march=x86-64','-static','-Wall','-Wextra','-Werror',
                        '-DZAG_PACKED','-DZAG_PREFIX_ONLY',here/'pixels.cpp',asm,'-o',packed],check=True)
        return scalar,packed

def run(exe,data,k,held,out,force=False,may_decline=False):
    src,dst=out/'in',out/'out'
    src.write_bytes(data)
    dst.unlink(missing_ok=True)
    rc=subprocess.run([exe,src,dst,str(k),str(held)],timeout=10,
                      env={**os.environ,**({'ZAG_TEST_SCALAR':'1'} if force else {})}).returncode
    if may_decline and rc==77:
        assert not dst.exists()
        return None
    assert rc==0,(exe,rc)
    result=dst.read_bytes()
    assert len(result)==len(data)
    return result

def route(scalar,packed,data,k,held,out,force=False):
    n=len(data)//4; cut=(n//16)*16
    if packed is None or held or cut==0:
        return run(scalar,data,k,held,out),'scalar'
    planes=[data[i*n:(i+1)*n] for i in range(4)]
    fast=run(packed,b''.join(p[:cut] for p in planes),k,0,out,force,True)
    if fast is None:
        return run(scalar,data,k,held,out),'scalar'
    rest=n-cut
    tail=run(scalar,b''.join(p[cut:] for p in planes),k,0,out) if rest else b''
    return b''.join(fast[i*cut:(i+1)*cut]+tail[i*rest:(i+1)*rest]
                    for i in range(4)),'split' if rest else 'packed'

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    native,packed=source_build(original,'original',d)
    scalar,changed_packed=source_build(changed,'changed',d)
    swapped_scalar,refused=source_build(swapped,'swapped',d)
    assert refused is None
    seq_scalar,refused=source_build(sequential,'sequential',d)
    assert refused is None
    non_ring=original.replace('v*9+bias','v/9+bias')
    ring_scalar,refused=source_build(non_ring,'non-ring',d)
    assert refused is None
    witness=b''.join(bytes([v])*17 for v in (2,3,0,17))
    assert packed is not None and changed_packed is not None
    out,path=route(scalar,changed_packed,witness,1,0,d)
    assert out==b''.join(bytes([v])*17 for v in (13,29,114,17))
    has_avx2=path!='scalar'
    if has_avx2: assert path=='split'
    assert route(scalar,changed_packed,witness,1,1,d)==(b''.join(bytes([v])*17 for v in (71,29,114,17)),'scalar')
    assert route(scalar,changed_packed,witness,1,0,d,True)==(out,'scalar')
    assert route(swapped_scalar,None,witness,1,0,d)[0]==b''.join(bytes([v])*17 for v in (2,32,114,17))
    assert route(seq_scalar,None,witness,1,0,d)[0]==b''.join(bytes([v])*17 for v in (18,80,114,17))
    inputs=random.Random(2301)
    count=0
    for real,fast in ((native,packed),(scalar,changed_packed),(swapped_scalar,None),(seq_scalar,None),(ring_scalar,None)):
        for n in (0,15,16,17,65,257):
            data=inputs.randbytes(n*4)
            for rounds in (0,1,12,64):
                for held in (0,1):
                    expected=run(real,data,rounds,held,d)
                    actual,selected=route(real,fast,data,rounds,held,d)
                    assert expected==actual,(real,n,rounds,held,selected)
                    if held or n<16 or fast is None or not has_avx2: assert selected=='scalar'
                    elif n%16: assert selected=='split'
                    else: assert selected=='packed'
                    count+=1
    print(f'PASS {count} exact output cases; changed scalar tail and held path; swapped, sequential and non-ring declined; AVX2={has_avx2}')
