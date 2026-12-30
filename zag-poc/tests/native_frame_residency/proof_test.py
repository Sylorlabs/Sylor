"""Falsifiers alter metadata/abstract records only; no executable generation."""
import pathlib,sys
from proof import read,prove
from audit import frames
p=pathlib.Path(sys.argv[1]); raw=read(p/'providers.raw')
f=next(x for x in frames((p/'providers.log').read_text()) if x[0]=='ztp_parse_i32')
_,_,start,events=f;end=events[-1][2]
ok,e=prove(raw,start,end,events)
assert len(e['loads'])==8 and len(e['stores'])==1
assert all(i in e['loads']+e['stores'] for i,(a,b) in enumerate(zip(raw,ok)) if a!=b)
def reject(name,index=None,row=None,ev=None):
    x=raw.copy()
    if index is not None:x[index]=row
    try:prove(x,start,end,events if ev is None else ev)
    except ValueError as exc:print(name,':',exc);return
    raise AssertionError(name)
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return k,d,s,imm,disp,l
reject('candidate address',14,op(25,0,5,disp=-24))
reject('indirect region overrun',25,op(24,1,0,disp=16))
reject('duplicate candidate store',12,op(24,5,0,disp=-24))
reject('uninitialized candidate',10,op(23,0,5,disp=-24))
reject('reserved r9',11,op(1,9,imm=1))
reject('unknown call',74,op(9,l=12))
reject('unknown syscall',74,op(1,0,imm=0))
reject('bad branch',40,op(11,l=999999))
reject('outside entry to body',0,op(10,l=35))
reject('escaped frame pointer',46,op(24,1,6))
reject('unmodeled partial frame operation',26,op(79,0,5,disp=-24))
reject('view reuse',ev=events[:1]+[(2,0,-8,2,0)]+events[1:])
reject('bad final extent',ev=events[:-1]+[(7,events[-1][1],end,8,0)])
print('13 refusal controls, positive original, abstract only')
