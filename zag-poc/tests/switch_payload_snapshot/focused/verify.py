import argparse,csv,hashlib,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('root',type=Path);p.add_argument('stock',type=Path);p.add_argument('driver',type=Path);p.add_argument('out',type=Path)
p.add_argument('--cpu',type=int,default=3)
a=p.parse_args()
root,stock,driver,out=[v.resolve() for v in [a.root,a.stock,a.driver,a.out]]
here=Path(__file__).parent.resolve()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(stock.read_bytes())=='ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca'
rev=subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()
top=Path(subprocess.check_output(['git','-C',root,'rev-parse','--show-toplevel'],text=True).strip())
assert rev=='b287e04fe118595f577f877fae29f70bb87a8133' and not out.is_relative_to(top)
assert not subprocess.check_output(['git','-C',root,'status','--porcelain','--untracked-files=no']).strip()
os.sched_setaffinity(0,{a.cpu})
out.mkdir(parents=True,exist_ok=False)
admitted={'owned-capture':2,'owned-uncaptured':1,'owned-full-width':1,'mixed-lifecycle':2}
expect_reason={'fallback-capture-escape':7,'fallback-grouped':6,'fallback-unsafe':4,'fallback-layout':5,'mixed-lifecycle':3}
cases=sorted((here/'fixtures').glob('*.syl'))
with (out/'parity.csv').open('w',newline='') as f:
    cw=csv.writer(f,lineterminator='\n')
    cw.writerow(('fixture','mode','route','source_sha256','elf_sha256','native_exit','stdout_sha','stderr_sha',
        'admitted','legacy','mode_guard','subject','owner','layout','grouped','capture'))
    for src in cases:
        name=src.stem
        reference=None
        last={}
        for mode in ('stock','base','snapshot'):
            for count in ((False,True) if mode!='stock' else (False,)):
                label=mode+('-count' if count else '')
                dst=out/f'{name}.{label}.elf'
                args=[stock if mode=='stock' else driver,src,dst]
                if mode!='stock':args.append(mode)
                if count:args.append('count')
                q=subprocess.run(args,cwd=root,capture_output=True,timeout=120)
                assert q.returncode==0 and dst.is_file(),(name,label,q.returncode,q.stdout[:256],q.stderr[:256])
                image=dst.read_bytes()
                run=subprocess.run([dst],cwd=out,capture_output=True,timeout=15)
                observed=(q.stdout,run.returncode,run.stdout,run.stderr)
                assert run.returncode==42,(name,label,run.returncode,run.stdout,run.stderr)
                if mode=='stock':reference=(image,observed)
                else:
                    assert observed==reference[1],(name,label,observed,reference[1])
                    changed=mode=='snapshot' and name in admitted
                    assert (image!=reference[0])==changed,(name,label,sha(image),sha(reference[0]))
                if count:
                    c=q.stderr.decode().strip().split('|')
                    assert len(c)==9 and c[0]=='PS_TOTAL',(name,label,q.stderr)
                    hits=list(map(int,c[1:]))
                    assert min(hits)>=0
                    if name=='direct-zir':assert hits==[0]*8 and q.stdout.strip()==b'zir-direct',(name,q.stdout,hits)
                    if mode=='base':assert hits[0]==0 and sum(hits[2:])==0
                    else:
                        assert hits[0]==admitted.get(name,0),(name,hits)
                        assert hits[0]+hits[1]==last['base-count'][1] and sum(hits[2:])==hits[1]
                        if name in expect_reason:assert hits[expect_reason[name]]>=1,(name,hits)
                        if name=='mixed-lifecycle':assert hits==[2,2,0,1,0,0,0,1],(name,hits)
                    last[label]=hits
                else:
                    assert q.stderr==b'',(name,label,q.stderr)
                    hits=['']*8
                cw.writerow((name,label,q.stdout.decode().strip().replace('\n','/'),sha(src.read_bytes()),
                    sha(image),run.returncode,sha(run.stdout),sha(run.stderr),*hits));f.flush()
        for mode in ('base','snapshot'):
            plain=out/f'{name}.{mode}.elf'; count=out/f'{name}.{mode}-count.elf'
            assert plain.read_bytes()==count.read_bytes(),(name,mode,'diagnostics changed ELF')
        print(name,last,flush=True)
