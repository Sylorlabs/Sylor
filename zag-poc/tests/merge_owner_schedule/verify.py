"""Bit-exact native oracle and mathematical logical-store counts (not timings)."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import random
import struct
import subprocess
import sys

pin, work = (Path(a).resolve() for a in sys.argv[1:])
here = Path(__file__).resolve().parent
commit = 'b287e04fe118595f577f877fae29f70bb87a8133'
def run(*args):
    return subprocess.run(args, cwd=work, capture_output=True, check=True, timeout=45).stdout
assert run('git','-C',pin,'rev-parse','HEAD').strip().decode()==commit
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
up=run('git','-C',pin,'show',commit+':zag-poc/programs/sort_bench.syl').decode()
stock=up[up.index('fn ms_merge('):up.index('// ── verification')]
(work/'run.syl').write_text(stock+(here/'driver.syl').read_text())
run(pin/'znc','build','run.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','sylor')
run('gcc','-O3','-march=native','-flto','-std=c17',here/'control.c','-o','c17')
run('g++','-O3','-march=native','-flto','-std=c++20','-x','c++',here/'control.c','-o','cpp20')
def oracle(data):
    cmp = old = new = 0
    n=len(data)
    runs=[[v] for v in data]
    while len(runs)>1:
        joined=[]
        new+=n
        for at in range(0,len(runs),2):
            left=runs[at]
            if at+1==len(runs):
                joined.append(left)
                continue
            right=runs[at+1]
            old+=2*(len(left)+len(right))
            i=j=0
            vals=[]
            while i<len(left) and j<len(right):
                cmp+=1
                if left[i]<=right[j]:
                    vals.append(left[i]);i+=1
                else:
                    vals.append(right[j]);j+=1
            joined.append(vals+left[i:]+right[j:])
        runs=joined
    assert (runs[0] if runs else [])==sorted(data)
    return (cmp,*sorted(data)),old,new
def pack(values):
    return struct.pack(f'<{len(values)}q',*values)
small = (x for n in range(7) for x in itertools.product((-2,0,2),repeat=n))
rng=random.Random(2309)
large=[]
for n in (7,8,9,63,64,65,511,512,513,4095,4096,4097,65535,65536,65537,262144):
    large += [(str(n)+'-random', [rng.randrange(-(1<<31),1<<31) for _ in range(n)])]
large += [('duplicates',[-(1<<31),1,1,(1<<31)-1,0]*819),
          ('ordered',list(range(8192))),('reversed',list(range(8192,0,-1)))]
stats={}
tests=0
all_cases=itertools.chain(((None,x) for x in small),large)
for label,values in all_cases:
    wanted,old,new=oracle(values)
    (work/'input').write_bytes(pack(values))
    for target in ('sylor','c17','cpp20'):
        for mode in ('stock','owner'):
            run(work/target,'input',str(len(values)),mode,'out')
            got=(work/'out').read_bytes()
            assert got==pack(wanted),(label,len(values),target,mode,len(got))
            tests+=1
    if label:
        stats[label]=dict(n=len(values),comparisons=wanted[0],stock_logical_stores=old,owner_logical_stores=new)
print(json.dumps(dict(pin=commit,native_exact_results=tests,actual_default_changed=False,
                      runtime_timed=False,holdouts=stats),indent=2))
