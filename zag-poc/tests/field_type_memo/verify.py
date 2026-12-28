from pathlib import Path
import argparse,csv,hashlib,os,subprocess
p=argparse.ArgumentParser()
p.add_argument('root',type=Path);p.add_argument('stock',type=Path);p.add_argument('driver',type=Path);p.add_argument('out',type=Path)
p.add_argument('--cpu',type=int,default=3)
p.add_argument('--case',action='append')
a=p.parse_args()
root,stock,driver,out=[q.resolve() for q in [a.root,a.stock,a.driver,a.out]]
here=Path(__file__).parent.resolve()
sha=lambda v:hashlib.sha256(v).hexdigest()
git=lambda *xs:subprocess.check_output(['git','-C',root,*xs],text=True).strip()
assert git('rev-parse','HEAD')=='b287e04fe118595f577f877fae29f70bb87a8133' and not git('status','--porcelain','--untracked-files=no')
assert sha(stock.read_bytes())=='ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca'
assert not out.is_relative_to(Path(git('rev-parse','--show-toplevel')))
os.sched_setaffinity(0,{a.cpu})
cases={x.stem:(x,42) for place in (here.parent/'field_type_shadow'/'fixtures',
                                     here/'verification-fixtures')
       for x in sorted(place.glob('*.syl'))}
cases.update(
    arm_smoke=(root/'selfhost/native/aarch64_smoke.syl',148),
    arm_encoder=(root/'tests/aarch64_memory_offset_encoder.syl',0),
    arm_optimizer=(root/'selfhost/native/aoptimize_test.syl',0),
    parser=(root/'selfhost/parse_test.syl',0),
)
names=a.case or list(cases)
out.mkdir(parents=True,exist_ok=False)
with (out/'validation.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('case','mode','route','source_sha256','elf_sha256','native_exit','native_stdout_sha256','native_stderr_sha256',
                'field_queries','legacy_scans','hits','fills','replacements','stale'))
    for name in names:
        src,rc=cases[name]
        old_image,route,out0,err0=None,None,None,None
        ref=None
        for mode in ('stock','base','memo'):
            for counts in (False,True) if mode!='stock' else (False,):
                key=mode+('-count' if counts else '')
                dst=out/f'{name}.{key}.elf'
                args=[stock if mode=='stock' else driver,src,dst]
                if mode!='stock':args.append(mode)
                if counts:args.append('count')
                q=subprocess.run(args,cwd=root,capture_output=True,timeout=160)
                assert q.returncode==0 and dst.is_file(),(name,key,q.returncode,q.stdout[:256],q.stderr[:256])
                b=dst.read_bytes()
                r=subprocess.run([dst],cwd=out,capture_output=True,timeout=20)
                assert r.returncode==rc,(name,key,r)
                if mode=='stock':
                    old_image,route,out0,err0=b,q.stdout,r.stdout,r.stderr
                else:
                    assert (b,q.stdout,r.stdout,r.stderr)==(old_image,route,out0,err0),(name,key,sha(old_image),sha(b))
                c=[]
                if counts:
                    line=q.stderr.decode().strip().split('|')
                    assert len(line)==7 and line[0]=='MEMO_TOTAL',(name,key,q.stderr)
                    c=list(map(int,line[1:]))
                    assert min(c)>=0
                    if mode=='base':
                        assert c[2:]==[0,0,0,0]
                        ref=c
                    else:
                        assert c[0]==ref[0] and c[1]+c[2]==ref[1],(name,ref,c)
                else: assert not q.stderr,(name,key,q.stderr)
                w.writerow((name,key,q.stdout.decode().strip().replace('\n','/'),sha(src.read_bytes()),sha(b),rc,sha(r.stdout),sha(r.stderr),*c))
                f.flush()
                if counts: print(name,mode,c,flush=True)
