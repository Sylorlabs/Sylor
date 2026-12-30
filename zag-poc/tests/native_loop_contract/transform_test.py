"""Refuse altered source-authority record or metadata, no generated execution."""
import pathlib,sys
from transform import transform,op
from proof import read
from audit import frames
p=pathlib.Path(sys.argv[1]);a=read(p/'providers.raw')
f=next(f for f in frames((p/'providers.log').read_text()) if f[0]=='ztp_parse_i32')
for mode in ('loop','extent'):
 b,e=transform(a,f,mode)
 lo,hi=e['region_start'],e['region_end']
 assert a[:lo]==b[:lo] and a[hi:]==b[lo+e['new_region_records']:]
def refuse(name,idx=None,repl=None,meta=None):
 q=a.copy();f2=f if meta is None else meta
 if idx is not None:q[idx]=repl
 try:transform(q,f2,'loop')
 except (ValueError,KeyError) as exc:print(name,':',exc);return
 raise AssertionError(name)
refuse('changed byte bound',367,op(1,0,imm=47))
refuse('changed magnitude bound',438,op(1,0,imm=2147483647))
refuse('changed signed zero condition',276,op(12,l=49))
refuse('extra memory effect',420,op(24,5,0,disp=-24))
refuse('external ingress',0,op(10,l=56))
refuse('reserved register',313,op(7,9))
refuse('altered frame extent',meta=[f[0],f[1],f[2],f[3][:-1]+[(7,10,573,8,0)]])
print('7 abstract refusal cases; no malformed binary generated')
