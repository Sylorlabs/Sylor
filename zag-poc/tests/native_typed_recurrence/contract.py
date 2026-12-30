"""Structural source-family recognizer over pinned compiler AST JSON.

AST JSON is a diagnostic projection, NOT complete type/effect authority.
Emission additionally requires exact independently captured raw body and frame
proof. No generic production admission is implied.
"""
import json,pathlib,copy
from dataclasses import dataclass,asdict
HERE=pathlib.Path(__file__).resolve().parent
def require(x,msg):
    if not x:raise ValueError(msg)
def alpha(f):
    require(f.get('kind')=='fn_decl' and len(f['params'])==1 and f['params'][0]['type']=='[]u8','slice signature')
    require(not f['extern'] and not f['annots'] and not f['tparams'],'function qualifiers')
    names={f['params'][0]['name']:'arg0'}
    def collect(x):
        if isinstance(x,list):
            for a in x:collect(a)
        elif isinstance(x,dict):
            if x.get('kind')=='let':
                n=x['name'];require(n not in names,'shadow/rebind')
                names[n]='v'+str(len(names))
            for v in x.values():collect(v)
    collect(f['body'])
    def rec(x):
        if isinstance(x,list):return [rec(a) for a in x]
        if not isinstance(x,dict):return x
        y={k:rec(v) for k,v in x.items()}
        if x.get('kind') in ('let','ident'):
            require(x['name'] in names,'nonlocal binding')
            y['name']=names[x['name']]
        if x.get('kind')=='fn_decl':
            y['name']='entry';y['params'][0]['name']='arg0'
        return y
    return rec(f)
@dataclass(frozen=True)
class Recurrence:
    profile:str
    accumulator_type:str
    index_type:str
    base:int
    initial:int
    digit_low:int
    digit_high:int
    offset:int
    limit:int|None
    quotient:int|None
    residues:tuple
    observable_mask:int|None
    readonly:bool=True
    step:int=1
def recognize(f):
    x=alpha(f)
    templates=json.loads((HERE/'templates.json').read_text())
    profiles=[k for k,v in templates.items() if x==v]
    require(len(profiles)==1,'unrecognized whole source structure')
    key=profiles[0]
    # Derive recurrence common fields from accepted typed source syntax, not
    # source function names or a manually selected register-expression string.
    loops=[q for q in x['body'] if q['kind']=='while'];require(len(loops)==1,'single loop')
    loop=loops[0];idx=loop['cond']['lhs']['name']
    defs={q['name']:q for q in x['body'] if q['kind']=='let'}
    updates=[q for q in loop['body'] if q['kind']=='assign' and q['target']['name']!=idx]
    require(len(updates)==1,'one accumulation')
    assign=updates[0];acc=assign['target']['name'];expr=assign['value']
    require(expr['op']=='+' and expr['lhs']['op']=='*' and expr['lhs']['lhs']['name']==acc,'affine multiply-add')
    base=int(expr['lhs']['rhs']['value']);initial=int(defs[acc]['value']['value'])
    at=defs[acc]['declared_type'];it=defs[idx]['declared_type']
    require(it=='i32' and base>0,'index/base')
    if key=='wrap':
        mask=int(x['body'][-1]['value']['rhs']['value'])
        require(at=='i32' and mask==2**31-1,'modular observation')
        return Recurrence(key,at,it,base,initial,0,255,0,None,None,(),mask)
    require(at=='i64' and base==10 and initial==0,'decimal type/base')
    cap=2**31
    require(cap*base+9<2**63,'tentative bound')
    if key=='pre':
        q,r=divmod(cap-1,base);q2,r2=divmod(cap,base)
        require(q==q2 and cap-1>=9,'quotient/remainder range')
        return Recurrence(key,at,it,base,initial,48,57,48,cap,q,(r,r2),None)
    return Recurrence(key,at,it,base,initial,48,57,48,cap,None,(),None)
