import argparse,csv,hashlib,json,os,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('work',type=Path)
p.add_argument('root',type=Path)
p.add_argument('stock',type=Path)
p.add_argument('captured',type=Path)
p.add_argument('--cpu',type=int,default=6)
a=p.parse_args()
os.sched_setaffinity(0,{a.cpu})
d,root,stock=a.work.resolve(),a.root.resolve(),a.stock.resolve()
candidate=d/'node-tag-driver'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(stock.read_bytes())=='ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca'
pin=json.loads((d/'trusted-sources.json').read_text())
for v in pin.values():
    for path,want in v['modules']:assert sha(Path(path).read_bytes())==want,path
out=d/'verified';out.mkdir(exist_ok=False)
cases=d/'inputs'
similar=cases/'tag-same-bytes-untrusted-path.syl'
similar.write_bytes(Path(pin['tags']['entry']).read_bytes())
direct=cases/'direct-zir.syl'
direct.write_text('fn add(x:i32,y:i32)i32{return x+y;} fn main()i32{return add(17,25);}\n')
fake=cases/'foreign-owner.syl'
fake.write_text('''struct Other { value:i64 }
union Node { good:Other, bad:Other }
fn node_code(n:*Node)i32 {
    return switch(n.*){.good=>|_x|42,.bad=>|_x|3,};
}
fn main()i32{
    let n:Node=Node{.good=Other{.value=9901}};
    return node_code(&n);
}
''')
struct=a.captured.resolve()
rt=(root/'selfhost/native/x86_test.syl').resolve()
seq=[('tags',Path(pin['tags']['entry']),True,None,42),
     ('timed',Path(pin['timed']['entry']),True,rt,0),
     ('trace',Path(pin['trace']['entry']),True,rt,0),
     ('same-bytes-untrusted-path',similar,False,None,42),
     ('captured-struct-control',struct,False,None,42),
     ('foreign-owner',fake,False,None,42),
     ('direct-zir',direct,False,None,42)]
def run(cmd,cwd,limit):
    return subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=limit)
with (out/'parity.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('fixture','mode','compile_route','source_sha256','elf_sha256','native_exit',
       'stdout_sha256','stderr_sha256','source_gate','ownership_gate','final_layout_gate','emitted'))
    def verify(name,src,admit,runtime_source,exit_ok):
        expected=None
        expected_out=None
        seen={}
        for label in ('stock','base','tag','base-count','tag-count'):
            dst=out/f'{name}.{label}.elf'
            args=[stock if label=='stock' else candidate,src,dst]
            if label!='stock':args.append(label.split('-')[0])
            if label.endswith('-count'):args.append('count')
            q=run(args,root,100)
            assert q.returncode==0 and dst.is_file(),(name,label,q.returncode,q.stdout[:1024],q.stderr[:1024])
            image=dst.read_bytes()
            rr=run([dst]+([runtime_source] if runtime_source else []),root,80)
            assert rr.returncode==exit_ok and rr.stderr==b'',(name,label,rr.returncode,rr.stdout[:256],rr.stderr[:256])
            route=q.stdout.decode().strip().replace('\n','/')
            if name=='direct-zir':assert route=='zir-direct'
            observed=(rr.returncode,rr.stdout,rr.stderr,route)
            if label=='stock':expected,expected_out=image,observed
            else:
                assert observed==expected_out,(name,label,route,expected_out[3])
                should_change=admit and label.startswith('tag')
                assert (image!=expected)==should_change,(name,label,'unexpected emitted bytes')
            counts=['']*4
            if label.endswith('-count'):
                parts=q.stderr.decode().strip().split('|')
                assert len(parts)==5 and parts[0]=='NT_TOTAL',(name,label,q.stderr)
                counts=list(map(int,parts[1:]))
                assert counts==([1]*4 if admit and label=='tag-count' else [0]*4),(name,label,counts)
                assert image==seen[label.split('-')[0]],(name,label,'count changed ELF')
            else:assert q.stderr==b'',(name,label,q.stderr)
            seen[label]=image
            w.writerow((name,label,route,sha(src.read_bytes()),sha(image),rr.returncode,sha(rr.stdout),
                        sha(rr.stderr),*counts));f.flush()
        print(name,'pass',sha(seen['base']),sha(seen['tag']),flush=True)
    for case in seq:verify(*case)
    # Own scratch root input; proof must fail even on a same-path comment-only edit.
    ts=Path(pin['tags']['entry'])
    old=ts.read_bytes()
    try:
        ts.write_bytes(old+b'\n// exact input byte gate negative\n')
        verify('same-path-byte-change',ts,False,None,42)
    finally:ts.write_bytes(old)
