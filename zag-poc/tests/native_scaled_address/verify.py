"""Replay after staging the pinned source archive and building both drivers."""
import json,re,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path

pin,work=map(lambda x:Path(x).resolve(),sys.argv[1:])
here=Path(__file__).resolve().parent
build=work/'zag-poc'
commit='b287e04fe118595f577f877fae29f70bb87a8133'
def run(cmd,expected=0):
    p=subprocess.run(cmd,cwd=build,capture_output=True,timeout=60)
    if expected is not None: assert p.returncode==expected,(cmd,p.returncode,p.stdout,p.stderr)
    return p
assert run(['git','-C',pin,'rev-parse','HEAD']).stdout.strip().decode()==commit
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
def source(path):return run(['git','-C',pin,'show',f'{commit}:zag-poc/{path}']).stdout
(build/'smoke.syl').write_bytes(re.sub(rb'@import\("std:([^"]+)"\)',rb'@import("std/\1.syl")',source('tests/zlib_inflate.syl')))
assert (build/'std/zlib_inflate.syl').read_bytes()==source('std/zlib_inflate.syl')
for n in ('cursor','lookup','wide','out_of_scope'):
    (build/f'{n}.syl').write_bytes((here/f'{n}.syl').read_bytes())

def recs(p):return list(struct.iter_unpack('<6q',p.read_bytes()))
result={}
for n in ('smoke','cursor','lookup','wide'):
    result[n]={}
    for role in ('off','on'):
        s=f'{n}-{role}'
        r=build/(s+'.records')
        b=build/(s+'.bin')
        a=list(map(int,run([work/'driver',n+'.syl',r,b,role,'unchecked']).stdout.split()))
        assert a[1]==len(recs(r))
        idx=[x for x in recs(r) if x[0]==159]
        assert all(x[1:]==(0,0,7,0,-1) for x in idx)
        result[n][role]=dict(raw=a[0],selected=a[1],text=a[2],indexed=len(idx))
    assert result[n]['off']['indexed']==0 and result[n]['on']['indexed']>0
    if n=='wide':
        args=[(('0',),33),(('1',),71),(('2305843009213693952',),33),(('2305843009213693953',),71),
              (('4294967296','compensated'),33),(('4294967297','compensated'),71)]
    else: args=[((),0)]
    for arg,rc in args:
        runs=[run([build/f'{n}-{r}.bin',*arg],rc) for r in ('off','on')]
        assert runs[0].stdout==runs[1].stdout and runs[0].stderr==runs[1].stderr==b''
        out=runs[0].stdout
        if n=='smoke': assert b'pass=14 fail=0\n' in out
        if n=='cursor':
            assert list(map(int,out.split()))==[2,2,0,0,3,0,1,5,0,2,7,0,2,2,0,0,3,0,1,5,0,-1,5,1,-1,7,1]
        if n=='lookup':
            want=[]
            for j in range(-128,128):
                for k,ix in ((128+j,j),(j&255,j&255)):
                    x=k%7*80-100
                    want.append(x if x<0 else x+13*k+1+ix)
            assert want==list(map(int,out.split()))
    if n=='wide':
        for role in ('off','on'):
            r=build/f'checked-{role}.records'
            run([work/'driver','wide.syl',r,build/f'checked-{role}.bin',role,'checked'])
            assert not any(x[0]==159 for x in recs(r))
        assert (build/'checked-off.bin').read_bytes()==(build/'checked-on.bin').read_bytes()
        a=run([build/'checked-on.bin','2305843009213693952'],None)
        assert a.returncode!=33 and b'raw pointer index arithmetic overflow' in a.stdout+a.stderr,(a.returncode,a.stdout,a.stderr)

for role in ('off','on'):
    r=build/f'scope-{role}.records'
    run([work/'driver','out_of_scope.syl',r,build/f'scope-{role}.bin',role,'unchecked'])
    assert not any(x[0]==159 for x in recs(r))
    run([build/f'scope-{role}.bin','1'],124)
assert (build/'scope-off.bin').read_bytes()==(build/'scope-on.bin').read_bytes()
result['out_of_scope']='identical image for byte read, i64 read, and i32 write'

# Independently assembled exact opcode bytes, all non-RSP indices (includes
# R12), all base/destination registers, four scales, signed disp32.
reg=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)]
(build/'matrix.s').write_text('.text\n'+''.join(f'lea -32769(%{b},%{i},{s}),%{d}\n'
    for d in reg for b in reg for i in reg if i!='rsp' for s in (1,2,4,8)))
run(['as','--64','matrix.s','-o','matrix.o'])
run(['objcopy','-O','binary','-j','.text','matrix.o','oracle.raw'])
run([work/'encode_probe','encoded.raw'])
assert (build/'encoded.raw').read_bytes()==(build/'oracle.raw').read_bytes()
# On this exact source pin and fixture, label 21 is inflate_huffman_decode
# (independently mapped in the stock view); label 22 is the next function.
def body(role):
    a=recs(build/f'smoke-{role}.records')
    i=next(i for i,r in enumerate(a) if r[0]==0 and r[5]==21)
    j=next(i for i,r in enumerate(a) if r[0]==0 and r[5]==22)
    return a[i:j]
off,on=body('off'),body('on')
triple=[(1,2,0,8,0,-1),(5,1,2,0,0,-1),(3,0,1,0,0,-1)]
indexed=(159,0,0,7,0,-1)
expected=[]
i=0
while i<len(off):
    if off[i:i+3]==triple:
        expected.append(indexed);i+=3
    else:
        expected.append(off[i]);i+=1
assert expected==on and on.count(indexed)==2
result['actual_decoder']=dict(before=len(off),after=len(on),indexed=2,
                              only_changes='two mov/imul/add triplets replaced by LEA')
result['assembler_matrix']=15360
result['checked']='identical image; arithmetic overflow diagnostic'
print(json.dumps(result,indent=2))
