"""Test admitted arithmetic and rejected width/effect/pressure boundaries."""
from pathlib import Path
import random
import subprocess
import sys

base, candidate, out = map(lambda s: Path(s).resolve(), sys.argv[1:4])
out.mkdir()
expect_same = "--same-code" in sys.argv[4:]
rng = random.Random(2301)
def i64(x):
    return ((x + 2**63) % 2**64) - 2**63
def lit(x):
    if x == -2**63:
        return '(0 - 9223372036854775807 - 1)'
    return str(x) if x >= 0 else f'(0 - {-x})'
tests = [
    ('fn poly(a:i64,b:i64,c:i64) i64 {return (a*7+b*19-c*5) & 4294967295;}', 'poly',
     lambda a,b,c: (a*7+b*19-c*5)&4294967295),
    ('fn blend(a:i64,b:i64,c:i64) i64 {return a-(b*c)+a*9;}', 'blend',
     lambda a,b,c: a-b*c+9*a),
    ('fn mask(a:i64,b:i64,c:i64) i64 {return (a+b*3)&c;}', 'mask',
     lambda a,b,c: (a+3*b)&c),
]
edge = [-2**63,-2**63+1,-2**31-1,-1,0,1,2**31-1,2**31,2**63-1]
rows = [(x,y,z) for x,y,z in zip(edge,reversed(edge),edge[3:]+edge[:3])]
rows += [tuple(rng.randrange(-2**63,2**63) for _ in range(3)) for _ in range(110)]
cmds, expected=[], []
for i,(a,b,c) in enumerate(rows):
    cmds.append(f'let a{i}:i64={lit(a)}; let b{i}:i64={lit(b)}; let c{i}:i64={lit(c)};')
    for _, name, oracle in tests:
        cmds.append(f'_zag_println(_zag_i64_to_str({name}(a{i},b{i},c{i})));')
        expected.append(str(i64(oracle(a,b,c))))
positive='\n'.join(z[0] for z in tests)+'\nfn main() i32 {\n'+'\n'.join(cmds)+'\nreturn 0;\n}'
negative = '''
fn narrow(a:i32,b:i32)i32 {return a+b;}
fn leftlit(a:i64)i64 {return 2147483647+a;}
fn pressure(a:i64,b:i64,c:i64,d:i64)i64 {return a+(b+(c*d));}
fn effect(a:i64)i64 {_zag_println("effect");return a+5;}
fn div(a:i64,b:i64)i64 {return a/b;}
fn main()i32 {
    let a:i64=1;
    _zag_println(_zag_i64_to_str(narrow(1,2) as i64));
    _zag_println(_zag_i64_to_str(leftlit(a)));
    _zag_println(_zag_i64_to_str(pressure(1,2,3,4)));
    _zag_println(_zag_i64_to_str(effect(a)));
    _zag_println(_zag_i64_to_str(div(10,2)));
    return 0;
}
'''
for name, content, exp in [('positive',positive,expected),('negative',negative, None)]:
    src=out/f'{name}.zag'
    src.write_text(content)
    bins=[]
    for i,driver in enumerate((base,candidate)):
        b=out/f'{name}-{i}'
        subprocess.run([driver,src,b,'owned'],check=True,timeout=40)
        stdout=subprocess.check_output([b],text=True,timeout=15).splitlines()
        if exp is None:
            exp=stdout
        assert stdout==exp, (name,i,next((j for j,(x,y) in enumerate(zip(stdout,exp)) if x!=y), None))
        bins.append(b.read_bytes())
    assert (bins[0]==bins[1]) == (expect_same or name=='negative')
print(f'PASS {len(expected)} i64 oracle rows per compiler; fallback-only ELF byte-identical')
