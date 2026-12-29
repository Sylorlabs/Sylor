"""Requires a finished stage-one CLI built from the separate research proposal."""
from hashlib import sha256
from pathlib import Path
import json,subprocess,sys

cli,pin,work=(Path(x).resolve() for x in sys.argv[1:4])
def get(path):
    return subprocess.check_output(['git','-C',pin,'show','HEAD:zag-poc/'+path])
def build(work,extra,target):
    r=subprocess.run([cli,'build','input.syl','--strict','--no-analyze','--no-zagd',
                      '--no-foreground-cache',*extra,'-o',target],
                     cwd=work,check=True,capture_output=True,timeout=150)
    return r.stdout+r.stderr
def h(p):return sha256(p.read_bytes()).hexdigest()
cases={
 'tiny':b'fn main()i32{return 42;}\n',
 'strings':get('examples/strings.syl'),
 'patterns':get('examples/patterns.syl'),
 'object-local':get('tests/fixtures/cabi_object_add.syl'),
 'object-external':get('tests/fixtures/cabi_object_import.syl'),
}
e={}
for name,src in cases.items():
    d=work/name;d.mkdir(parents=True)
    (d/'input.syl').write_bytes(src)
    obj=name.startswith('object-')
    args=[]
    if obj:
        args+=['--emit-obj']
        (d/'sylor.mod').write_text('name = "cabiobject"\nversion = "0"\nedition = "2027"\n')
    off=build(d,args,'off');on=build(d,[*args,'--research-signed-encoder'],'on')
    (d/'off.log').write_bytes(off);(d/'on.log').write_bytes(on)
    assert b'znc research encoder route=' not in off
    assert (d/'off').read_bytes()==(d/'on').read_bytes()
    if obj:
        assert b'znc research encoder route=' not in on
        metadata=subprocess.check_output(['readelf','-h','-rW',d/'on'])
        assert b'REL (Relocatable file)' in metadata
        if name=='object-external':assert b'R_X86_64_PLT32' in metadata
        e[name]=dict(bytes_equal=True,route='stock-object',sha256=h(d/'on'))
    else:
        assert on.count(b'znc research encoder route=1\n')==1,on
        a,b=(subprocess.run([d/m],cwd=d,capture_output=True,timeout=5) for m in ('off','on'))
        assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr)
        e[name]=dict(bytes_equal=True,route='signed',sha256=h(d/'on'),status=b.returncode)
print(json.dumps(dict(stage1_sha256=h(cli),cases=e),indent=2))
