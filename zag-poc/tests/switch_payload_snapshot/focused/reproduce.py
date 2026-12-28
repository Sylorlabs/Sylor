import argparse,datetime,hashlib,json,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('root',type=Path);p.add_argument('focus',type=Path)
p.add_argument('stock',type=Path);p.add_argument('work',type=Path)
p.add_argument('--build-cpu',type=int,default=2);p.add_argument('--check-cpu',type=int,default=3)
a=p.parse_args();root,focus,stock,work=[v.resolve() for v in (a.root,a.focus,a.stock,a.work)]
here=Path(__file__).resolve().parent
git=lambda *xs:subprocess.check_output(['git','-C',root,*xs],text=True).strip()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seed=root/'znc'
assert git('rev-parse','HEAD')=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not work.is_relative_to(Path(git('rev-parse','--show-toplevel')))
assert not work.is_relative_to(here)
assert sha(seed)=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
assert sha(focus)=='a8cc9e2329b512f50fee92d0337e195644e03815f722cd0daa607a87a1cf1d3f'
assert sha(stock)=='ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca'
work.mkdir(exist_ok=False,parents=True)
overlay=work/'snapshot'
driver=work/'payload-snapshot-driver'
with (work/'source-pins.txt').open('w') as f:
    subprocess.run([sys.executable,here/'prepare.py',root,overlay,focus],check=True,stdout=f)
argv=['timeout','420','taskset','-c',str(a.build_cpu),str(seed),'selfhost/native/research_payload_snapshot.syl',
      '-o',str(driver),'--no-zagd','--no-analyze','--no-foreground-cache']
start=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.monotonic_ns()
with (work/'build.log').open('wb') as f:
    r=subprocess.run(argv,cwd=overlay,stdout=f,stderr=subprocess.STDOUT)
record=dict(argv=argv,start=start,elapsed_ns=time.monotonic_ns()-t0,
            end=datetime.datetime.now(datetime.timezone.utc).isoformat(),returncode=r.returncode)
if driver.is_file():record.update(elf_sha256=sha(driver),elf_bytes=driver.stat().st_size)
(work/'build-provenance.json').write_text(json.dumps(record,indent=2)+'\n');r.check_returncode()
subprocess.run([sys.executable,here/'verify.py',root,stock,driver,work/'verified','--cpu',str(a.check_cpu)],check=True)
