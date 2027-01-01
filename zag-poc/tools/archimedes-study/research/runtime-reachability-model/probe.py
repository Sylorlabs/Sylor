"""Review model for actual embedded decimal source; never used to authorize emission."""
import re,sys,json,pathlib,itertools,hashlib
base=pathlib.Path(sys.argv[1])
native=base/'zag-poc/selfhost/native'
files=['decimal_runtime.syl','decimal_binary.syl','decimal_series_runtime.syl','decimal_series_wide.syl']
lex=re.compile(r'//[^\n]*|"(?:[^"\\]|\\.)*"|[A-Za-z_][A-Za-z_0-9]*|\S')
def tokenize(s):
    return [t for t in lex.findall(s) if not t.startswith('//') and not t.startswith('"')]
def parse(s):
    ts=tokenize(s);i=0;funcs={}
    while i<len(ts):
        assert ts[i]=='fn' and ts[i+1].startswith('__ad27_'),ts[i:i+4]
        name=ts[i+1];assert name not in funcs
        start=i;i+=2
        while i<len(ts) and ts[i]!='{':i+=1
        assert i<len(ts)
        body=i+1;d=1;i+=1
        while d:
            d+=(ts[i]=='{')-(ts[i]=='}');i+=1
        refs=set()
        for j,t in enumerate(ts[body:i-1],body):
            if t.startswith('__ad27_') and t not in ('__ad27_DIGITS','__ad27_CARRY_DIGITS'):
                # Reject escaped address, unfamiliar private symbol, indirect target; not a general parser
                assert ts[j+1]=='(',(name,t)
                refs.add(t)
        funcs[name]=(refs,i-start)
    return funcs
def closure(g,roots):
    assert roots<=g.keys()
    seen=set(roots);q=list(roots)
    for v in q:
        assert g[v][0]<=g.keys(),(v,g[v])
        for dep in g[v][0]-seen:seen.add(dep);q.append(dep)
    return seen
def oracle(g,roots):
    # Different algorithm: transitive relation by repeated graph-wide fixed point
    r={v:{v}|g[v][0] for v in g}
    while True:
        n={v:set.union(*(r[x] for x in ds)) for v,ds in r.items()}
        if n==r:break
        r=n
    return set().union(*(r[x] for x in roots))
def scenario(name,part,roots):
    g={}
    for f in part:
        assert not (g.keys() & parsed[f].keys())
        g.update(parsed[f])
    assert all(v[0]<=g.keys() for v in g.values())
    keep=closure(g,set(roots));assert keep==oracle(g,set(roots))
    dead=set(g)-keep
    return dict(case=name,total=len(g),kept=len(keep),excluded=sorted(dead),excluded_lexical_tokens=sum(g[n][1] for n in dead),total_lexical_tokens=sum(x[1] for x in g.values()))
parsed={f:parse((native/f).read_text()) for f in files}
a,b,c,d=files
allg={k:v for p in parsed.values() for k,v in p.items()}
# Exhaustive powerset of direct roots in actual base runtime. Reachability not a semantic oracle.
checks=0
for i in range(1<<len(parsed[a])):
    roots={v for j,v in enumerate(parsed[a]) if i&(1<<j)}
    assert closure(parsed[a],roots)==oracle(parsed[a],roots)
    checks+=1
def r(*s):return ['__ad27_'+x for x in s]
# Explicit hypothetical root plans tied to emitter cases; NOT actual emitted AST.
scenarios=[
scenario('frost/payment fixed arithmetic + exact print only', [a], r('print')),
scenario('unknown trip count tagged update + compare, no print', [a], r('literal','keep','add','cmp','replace','drop')),
scenario('runtime metered charge + exact print guarded series', [a,c],r('literal','integer','keep','add','replace','drop','series_try','print')),
scenario('tagged operation + binary observation, no text', [a,b], r('literal','integer','add','keep','replace','drop','binary')),
scenario('wide-series and binary full generated runtime', [a,b,c,d], r('literal','integer','add','keep','replace','drop','series_try_wide','binary','print')),
]
# General graph controls: private recursive component not rooted, address escape refuses,
# unknown private reference fails even in dead block, duplicate generated symbol fails.
for s in ['fn __ad27_a() i64 { return __ad27_b; }','fn __ad27_a() i64 {} fn __ad27_a() i64 {}']:
    try:parse(s)
    except AssertionError:pass
    else:raise AssertionError('must refuse')
g=parse('fn __ad27_a() i64 { return __ad27_b(); } fn __ad27_b() i64 { return __ad27_a(); } fn __ad27_c() i64 { return 3; }')
assert closure(g,{'__ad27_c'})=={'__ad27_c'}
assert closure(g,{'__ad27_a'})=={'__ad27_a','__ad27_b'}
print(json.dumps(dict(file_sha256={x:hashlib.sha256((native/x).read_bytes()).hexdigest() for x in files},graph={k:sorted(v[0]) for k,v in allg.items()},base_root_sets=checks,scenarios=scenarios),indent=2))
