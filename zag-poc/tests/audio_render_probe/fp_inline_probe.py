"""Same-source exact FP call rewrite: native byte and fallback checks."""
import array
import csv
import hashlib
import math
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import sys
import time

base,test,out=map(lambda p:Path(p).resolve(),sys.argv[1:4])
out.mkdir()
here=Path(__file__).resolve().parent
src=(here/'../../examples/audio_render.zag').read_text()
prefix=src.split('fn main() i32 {',1)[0]
src=out/'audio.zag'
src.write_text(prefix+(here/'harness.zag').read_text())

def build(path,name,driver):
    dest=out/name
    subprocess.run([driver,path,dest,'owned'],check=True,timeout=60)
    return dest

audio=[build(src,name,driver) for name,driver in (('base',base),('candidate',test))]
bits=[subprocess.check_output([p],timeout=10) for p in audio]
assert bits[0]==bits[1] and len(bits[0])==540507*8
assert audio[0].read_bytes()!=audio[1].read_bytes(), 'rewrite did not apply'
arr=array.array('d')
arr.frombytes(bits[0])
k=0
for block in range(33):
    inc=(73+37*block)*0.0001
    phase=0.0
    for _ in range(16384-block%11):
        assert math.isfinite(arr[k]) and abs(arr[k]-0.5*math.sin(phase))<2e-15
        phase+=inc;k+=1
print('PASS 540507 original audio samples byte-identical',hashlib.sha256(bits[0]).hexdigest(),flush=True)

entry='''
fn main()i32{
    let arg:[]u8=_zag_read_file(_zag_arg(1));
    if(arg.len!=16){return 2;}
    let a:*f64=(&arg[0]) as *f64;
    let b:*f64=(&arg[8]) as *f64;
    let out:[]f32=zalloc(1);
    out[0]=multiply(a.*,b.*);
    let base:i64=(&out[0]) as i64;
    let written:i64=_zag_raw_syscall(1,1,base,8,0,0,0);
    zfree(out);
    _zag_str_free(arg);
    if(written!=8){return 3;}
    return 0;
}
'''
edge=out/'edges.zag'
edge.write_text('fn multiply(x:f64,y:f64)f64{return x*y;}\n'+entry)
pair=[build(edge,name,driver) for name,driver in (('base-edge',base),('candidate-edge',test))]
assert pair[0].read_bytes()!=pair[1].read_bytes()
values=[0,1,0x8000000000000000,0x8000000000000001,0x0010000000000000,
        0x3fe0000000000000,0x3ff0000000000000,0x7fefffffffffffff,
        0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001,0x7ff8000000000042,
        0xfff8000000000030,0x7ff0000000000001]
inp=out/'edge.bin'
for a in values:
    for b in values:
        inp.write_bytes(struct.pack('<QQ',a,b))
        first,second=(subprocess.check_output([p,inp],timeout=5) for p in pair)
        assert len(first)==8 and first==second,(hex(a),hex(b),first.hex(),second.hex())
print(f'PASS {len(values)**2} exact signed-zero/subnormal/infinite/NaN pairs',flush=True)
for idx,(body,program) in enumerate([
    ('return y*x;',entry),
    ('let temp:f64=x*y;return temp;',entry),
    ('return x*y;',entry.replace('multiply(a.*,b.*)','multiply(a.*,2)')),
]):
    path=out/f'rejected-{idx}.zag'
    path.write_text('fn multiply(x:f64,y:f64)f64{'+body+'}\n'+program)
    left,right=(build(path,f'rejected-{idx}-{j}',d) for j,d in enumerate((base,test)))
    assert left.read_bytes()==right.read_bytes(),path
print('PASS swapped operands, extra statement and implicit integer coercion keep fallback bytes',flush=True)

effects=out/'effects.zag'
effects.write_text("""
fn first() f64 {_zag_eprintln("left");return 2.0;}
fn second() f64 {_zag_eprintln("right");return 0.5;}
fn multiply(x:f64,y:f64)f64{return x*y;}
"""+entry.replace('multiply(a.*,b.*)','multiply(first(),second())'))
for i,d in enumerate((base,test)):
    exe=build(effects,f'effects-{i}',d)
    got=subprocess.run([exe,inp],capture_output=True,check=True,timeout=5)
    assert got.stderr.splitlines()==[b'left',b'right']
    assert got.stdout==struct.pack('<d',1.0)
print('PASS effectful caller arguments evaluated once, left to right',flush=True)

def fsin_calls(code):
    # Our static ELFs intentionally omit section headers. Isolate the
    # entry-containing executable PT_LOAD rather than disassembling data.
    image=code.read_bytes()
    assert image[:6]==b'\x7fELF\x02\x01'
    entry,phoff=struct.unpack_from('<QQ',image,24)
    es,n=struct.unpack_from('<HH',image,54)
    segments=[struct.unpack_from('<IIQQQQQQ',image,phoff+es*i) for i in range(n)]
    _,_,off,vaddr,_,size,_,_=next(p for p in segments if p[0]==1 and p[1]&1 and p[3]<=entry<p[3]+p[5])
    raw=code.with_suffix('.text')
    raw.write_bytes(image[off+entry-vaddr:off+size])
    asm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',raw],text=True)
    todo=asm.split('\tfsin',1)[1]
    for line in todo.splitlines():
        if '\tj' in line: break
        if '\tcall' in line: return 1
    return 0
if fsin_calls(audio[0])!=1 or fsin_calls(audio[1])!=0:
    raise RuntimeError('did not remove gain call after the existing FSIN path')
print('PASS native FSIN retained; following gain call removed',flush=True)

rows=[]
rng=random.Random(97180)
with open(os.devnull,'wb') as sink:
    for _ in range(3):
        for exe in audio:
            subprocess.run([exe],stdout=sink,stderr=subprocess.PIPE,timeout=10,check=True)
    for n in range(15):
        order=list(enumerate(audio))
        rng.shuffle(order)
        for i,exe in order:
            started=time.perf_counter()
            subprocess.run([exe],stdout=sink,stderr=subprocess.PIPE,timeout=10,check=True)
            rows.append((n,i,time.perf_counter()-started))
with (out/'packed-results.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(('pair','variant','seconds'));w.writerows(rows)
b=[v for n,i,v in rows if i==0]
c=[v for n,i,v in rows if i==1]
print('median ms',statistics.median(b)*1e3,statistics.median(c)*1e3)
print('paired speedup',statistics.median(x/y for x,y in zip(b,c)),sum(x>y for x,y in zip(b,c)))
