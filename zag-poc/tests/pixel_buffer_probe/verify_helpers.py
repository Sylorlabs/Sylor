"""Compile real scalar Zag helpers, then run the Zag-emitted AVX2 bytes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
seed = Path(sys.argv[1]).resolve()
src = r'''
fn tone(v:i64,bias:i64)i64{return (v*9+bias)&255;}
fn contrast(v:i64,base:i64)i64{return (v*v+base*3+17)&255;}
fn custom(v:i64,r:i64,seed:i64)i64{return (v*(r+7)-seed+131)&255;}
fn arbitrary(renamed:i64,q:i64,p:i64)i64{return ((q-99)*(p+2)-renamed*13)&255;}
fn identity(x:i64)i64{return x&255;}
'''
bad = {
    'script': 'script; fn f(a:i64)i64{return a&255;}',
    'divide': 'fn f(a:i64)i64{return (a/2)&255;}',
    'threshold': 'fn f(a:i64)i64{if(a>127){return (a+1)&255;}return a&255;}',
    'missing-mask': 'fn f(a:i64)i64{return a*9;}',
    'other-mask': 'fn f(a:i64)i64{return a&127;}',
    'different-type': 'fn f(a:i32)i64{return (a*9)&255;}',
    'unknown-id': 'fn f(a:i64)i64{return (a+missing)&255;}',
    'call': 'fn z(a:i64)i64{return a;} fn f(a:i64)i64{return z(a)&255;}',
    'duplicate-name': 'fn f(a:i64)i64{return a&255;} fn f(b:i64)i64{return b&255;}',
    'public': 'pub fn f(a:i64)i64{return a&255;}',
    'too-wide': 'fn f(a:i64)i64{return (a*a*a*a)&255;}',
    'too-large-literal': 'fn f(a:i64)i64{return (a*256)&255;}',
    'duplicate-binding': 'fn f(a:i64,a:i64)i64{return a&255;}',
    'side-effect': 'fn f(a:i64)i64{_zag_print("oops");return a&255;}',
}
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    probe=p/'compiler'
    subprocess.run([seed,'--no-zagd','--no-foreground-cache','--no-analyze',
                    'selfhost/native/packed_helper_probe.zag','-o',probe],cwd=root,check=True)
    input_file=p/'scalar.zag'
    input_file.write_text(src)
    asm='.section .note.GNU-stack,"",@progbits\n.text\n'
    for name in ('tone','contrast','custom','arbitrary','identity'):
        binary=p/f'{name}.bin'
        subprocess.run([probe,input_file,name,binary],cwd=p,check=True)
        assert binary.stat().st_size>0
        asm+=f'.globl p_{name}\n.type p_{name},@function\np_{name}:\n.incbin "{binary}"\n'
    for label,code in bad.items():
        input_file.write_text(code)
        dest=p/(label+'.bin')
        rc=subprocess.run([probe,input_file,'f',dest],cwd=p).returncode
        assert rc==2 and not dest.exists(),(label,rc)
    (p/'zag.mod').write_text('name = "probe"\nedition = "2027"\n')
    input_file.write_text('fn f(a:i64)i64{return a&255;}')
    dest=p/'edition.bin'
    rc=subprocess.run([probe,input_file,'f',dest],cwd=p).returncode
    assert rc==2 and not dest.exists(),('edition',rc)
    print(f'PASS {len(bad)+1} negative source witnesses without emitted code',flush=True)
    (p/'generated.s').write_text(asm)
    subprocess.run([os.getenv('CC','cc'),'-O2','-march=x86-64','-Wall','-Wextra','-Werror',
                    Path(__file__).resolve().with_name('verify_helpers.c'),'generated.s','-o','run'],cwd=p,check=True)
    subprocess.run([p/'run'],cwd=p,check=True)
