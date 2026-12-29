from pathlib import Path
from hashlib import sha256
import json
import struct
import subprocess
import sys

pin,driver,work=(Path(a).resolve() for a in sys.argv[1:])
def run(args,d,ok=True):
    p=subprocess.run(args,cwd=d,capture_output=True,timeout=20)
    if ok:p.check_returncode()
    return p
def src(path):
    return run(['git','-C',pin,'show','HEAD:zag-poc/'+path],pin).stdout.decode()
def function(text,start):
    begin=text.index('fn '+start+'(')
    return text[begin:text.index('\n}',begin)+3]
ch=function(src('selfhost/lex.syl'),'ch')
index=function(src('selfhost/parse.syl'),'index_of')
fixtures={
    'lexer':(ch+'''
fn main()i32{
    let a:[]u8=_zag_read_file("bytes");
    let i:i32=0;
    while(i<256){if(ch(a,i)!=i){return 2;}i=i+1;}
    if(ch(a,0-1)!=0||ch(a,a.len)!=0){return 3;}
    return 42;
}
''',1,42),
    'parser':(index+'''
fn main()i32{
    let a:[]u8=_zag_read_file("bytes");
    let i:i32=0;
    while(i<256){if(index_of(a,i)!=i){return 2;}i=i+1;}
    if(index_of(a,256)!=0-1){return 3;}
    return 42;
}
''',1,42),
    'bounds':('''
fn direct(a:[]u8,i:i32)i32{return a[i] as i32;}
fn main()i32{let a:[]u8=_zag_read_file("bytes");return direct(a,a.len);}
''',1,None),
    'effects':('''
fn marked_base(a:[]u8)[]u8{_zag_print("base ");return a;}
fn marked_index()i32{_zag_print("index ");return 255;}
fn main()i32{
    let a:[]u8=_zag_read_file("bytes");
    if((marked_base(a)[marked_index()] as i32)!=255){return 2;}
    return 42;
}
''',1,42),
    'signed':('''
fn direct(a:[]u8,i:i32)i32{return (a[i] as i8) as i32;}
fn main()i32{
    let a:[]u8=_zag_read_file("bytes");
    if(direct(a,128)!=0-128||direct(a,255)!=0-1){return 3;}
    return 42;
}
''',0,42),
    'word':('''
fn direct(a:*i64,i:i32)i32{return a[i] as i32;}
fn main()i32{
    let a:*i64=_zag_malloc(8) as *i64;
    a[0]=4294967295;
    if(direct(a,0)!=0-1){return 3;}
    return 42;
}
''',0,42),
}
def rows(data):
    return list(struct.iter_unpack('<6q',data))
def op(k,d=0,s=0,imm=0,disp=0,l=-1):
    return (k,d,s,imm,disp,l)
sext=[op(8),op(1,1,0,4294967295),op(20,0,1),
      op(1,1,0,2147483648),op(22,0,1),op(4,0,1),op(7)]
def removed(a,b):
    if a==b:return 0
    i=j=count=0
    while i<len(a) and j<len(b):
        # Leading LOAD8; PUSH have already matched before the normalization.
        horizon=min(8,len(b)-j)
        if (i>=2 and a[i-2:i]==[op(79),op(7)] and
                a[i:i+len(sext)]==sext and b[j:j+horizon]==a[i+len(sext):i+len(sext)+horizon]):
            count+=1
            i+=len(sext)
        else:
            assert a[i]==b[j],(i,j,a[i:i+9],b[j:j+4])
            i+=1;j+=1
    assert i==len(a) and j==len(b),(i,len(a),j,len(b))
    return count
work.mkdir()
e={}
for case,(code,want,status) in fixtures.items():
    d=work/case;d.mkdir()
    (d/'input.syl').write_text(code)
    (d/'bytes').write_bytes(bytes(range(256)))
    for mode in ('off','on'):
        run([driver,'input.syl',mode+'.records',mode,mode],d)
    a,b=[rows((d/(m+'.records')).read_bytes()) for m in ('off','on')]
    assert removed(a,b)==want,(case,len(a),len(b))
    run([pin/'znc','build','input.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','seed'],d)
    obs=[run([d/m],d,False) for m in ('off','on','seed')]
    exact=[(o.returncode,o.stdout,o.stderr) for o in obs]
    assert exact[0]==exact[1]==exact[2],(case,exact)
    if status is not None:assert obs[1].returncode==status,(case,obs[1])
    else:assert obs[1].returncode!=0 and b'slice index out of bounds' in obs[1].stdout+obs[1].stderr
    if case=='effects':assert obs[1].stdout==b'base index ' and not obs[1].stderr
    if want==0:assert (d/'off').read_bytes()==(d/'on').read_bytes()
    e[case]=dict(stock_records=len(a),candidate_records=len(b),removed_casts=want,exit=obs[1].returncode,
                 image_sha256=sha256((d/'on').read_bytes()).hexdigest())
print(json.dumps(e,indent=2))
