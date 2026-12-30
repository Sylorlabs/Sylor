import copy,sys,pathlib,json
from region import recognize
e=pathlib.Path(sys.argv[1]);f=next(x for x in json.loads((e/'rect-perf.json').read_text())['decls'] if x.get('name')=='jacobi_step')
def body(t):return t['body'][3]['body'][4]['body']
mutations=[
 ('annotation',lambda t:t['annots'].clear()),
 ('dest-owner',lambda t:body(t)[2]['target']['base'].update(name='src')),
 ('stride',lambda t:t['body'][3]['body'][4]['body'][3]['value']['rhs'].update(value='2')),
 ('read-outside-halo', lambda t:body(t)[1]['value']['lhs']['lhs']['lhs']['index']['rhs'].update(value='2')),
 ('type',lambda t:body(t)[0].update(declared_type='f32')),
 ('call',lambda t:body(t)[0].update(value={'kind':'call','callee':{'kind':'ident','name':'side'},'args':[]})),
 ('shadow',lambda t:body(t)[1].update(name='x')),
 ('unsupported-op',lambda t:body(t)[2]['value'].update(op='/')),
 ('constant-not-power-two',lambda t:body(t)[2]['value']['lhs']['lhs'].update(value='0.3')),
 ('extra-store',lambda t:body(t).insert(3,copy.deepcopy(body(t)[2]))),
 ('outer-domain',lambda t:t['body'][3]['cond'].update(op='<=')),
 ('wrong-store-index',lambda t:body(t)[2]['target']['index'].update(op='-'))]
out=[]
for label,fn in mutations:
 g=copy.deepcopy(f);fn(g)
 try:recognize(g)
 except (ValueError,KeyError,IndexError,TypeError):out.append(label)
 else:raise AssertionError(label)
# Guard model only; no invalid pointer execution.
def ok(a,b,nx,ny):
 n=nx*ny*8
 return 3<=nx<=4096 and 3<=ny<=4096 and a>0 and b>0 and a%8==b%8==0 and max(a+n,b+n)<2**63 and (a+n<=b or b+n<=a)
tests=[(8,8+3*3*8,3,3,True),(80,8,3,3,True),(8,16,3,3,False),(8,8,3,3,False),(1,1000,3,3,False),(0,1000,3,3,False),(2**63-8,8,3,3,False),(8,1024,2,3,False),(8,2**31,4097,3,False)]
for a,b,x,y,p in tests:assert ok(a,b,x,y)==p
print(json.dumps(dict(ast_refusals=out,numeric_guard_cases=len(tests),negative_native_overlaps='see bit fixtures; invalid numeric only modeled'),indent=2))
