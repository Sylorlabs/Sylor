from hashlib import sha256
from pathlib import Path
import json,subprocess,sys

driver,pin,archived,work=(Path(x).resolve() for x in sys.argv[1:5])
capture=Path(sys.argv[5]).resolve() if len(sys.argv)>5 else None
def cmd(args,**kwargs):
    return subprocess.run(args,check=True,capture_output=True,timeout=120,**kwargs)
def h(p):
    return sha256(p.read_bytes()).hexdigest()
def upstream(name):
    return cmd(['git','-C',pin,'show','HEAD:zag-poc/'+name]).stdout
fixtures={
 'tiny':b'fn main()i32{return 42;}\n',
 'branch':b'fn bias(a:i64)i64{if(a<0){return a-3;}return a+7;}\nfn main()i32{return bias(6) as i32;}\n',
 'strings':upstream('examples/strings.syl'),
 'patterns':upstream('examples/patterns.syl'),
}
res={}
for name,source in fixtures.items():
    d=work/name;d.mkdir(parents=True)
    src=d/'input.syl';src.write_bytes(source)
    if capture:
        cmd([capture,src,d/"records",d/"data",d/"raw-elf"],cwd=d)
    receipts={}
    for mode in ('off','on'):
        args=[driver,d/'records',d/'data',d/mode,mode] if capture else [driver,src,d/mode,mode,'strict-x86-exe']
        p=cmd(args,cwd=d)
        assert not p.stderr and p.stdout.endswith(b'|'),(name,mode,p)
        receipts[mode]=tuple(map(int,p.stdout[:-1].split(b'|')))
        assert receipts[mode][0]==(mode=='on')
    assert receipts['off'][1:]==receipts['on'][1:]
    assert (d/'off').read_bytes()==(d/'on').read_bytes()
    opts=['--strict','--no-analyze','--no-zagd','--no-foreground-cache']
    p=cmd([pin/'znc','build',src,*opts,'-o',d/'stock-cli'],cwd=d)
    assert (d/'stock-cli').is_file(),p
    obs=[subprocess.run([d/role],capture_output=True,timeout=5) for role in ('off','on','stock-cli')]
    assert all((x.returncode,x.stdout,x.stderr)==(obs[0].returncode,obs[0].stdout,obs[0].stderr) for x in obs)
    if capture:receipts={k:(v[0],0,*v[1:]) for k,v in receipts.items()}
    result=dict(commit_path='ZIR scalar' if receipts['on'][1]==1 else 'captured AST bridge' if capture else 'AST bridge',
                machine_records=receipts['on'][2],code_bytes=receipts['on'][3],
                candidate_consumed=True,focused_sha256=h(d/'on'),stock_cli_sha256=h(d/'stock-cli'),
                full_seed_cli_bytes_equal=(d/'stock-cli').read_bytes()==(d/'on').read_bytes(),
                execution_equal=True,exit_status=obs[0].returncode,
                output_sha256=sha256(obs[0].stdout).hexdigest())
    res[name]=result

# Static audit of the separately generated, unbuilt CLI patch.
n=archived/'znc.syl'; patched=archived/'znc_research_unbuilt.syl'
old=n.read_text(); new=patched.read_text()
assert new.count('code=signed_executable_code(opt,research,&route);')==1
assert old.count('code=encode(opt);')==2 and new.count('code=encode(opt);')==1
before='let encoded:X86Encoded=encode_with_labels_mode(opt,driver_module_mode);code=encoded.text;object_labels=encoded.labels;object_relocs=encoded.relocs;'
assert old.count(before)==new.count(before)==1
assert old.count('write_elf_exec_data_lib(out, code, 0, data, ml.text)')==new.count('write_elf_exec_data_lib(out, code, 0, data, ml.text)')==1
print(json.dumps(dict(focused_runs=res,stock_cli_hash_matched=sum(x['full_seed_cli_bytes_equal'] for x in res.values()),
                      patched_cli_built=False,object_route_tested=False,timing=False),indent=2))
