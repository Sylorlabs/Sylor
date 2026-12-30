import pathlib,sys,json,copy
from contract import recognize
from lower import lower,op
from proof import read
from audit import frames
w=pathlib.Path(sys.argv[1])
f=next(f for f in json.loads((w/'hash_capture.json').read_text())['decls'] if f.get('name')=='hash_key')
for label,modify in [
 ('changed accumulator type',lambda x:x['body'][0].update(declared_type='i64')),
 ('changed mask',lambda x:x['body'][-1]['value']['rhs'].update(value='65535')),
 ('wrong induction',lambda x:x['body'][2]['body'][1]['value']['rhs'].update(value='2')),
 ('new side effect',lambda x:x['body'][2]['body'].append({'kind':'expr_stmt','expr':{'kind':'call'}})),
 ('param raw pointer',lambda x:x['params'][0].update(type='*u8')),
 ('duplicate binding',lambda x:x['body'][1].update(name=x['body'][0]['name'])),
]:
 q=copy.deepcopy(f);modify(q)
 try:recognize(q)
 except ValueError as e:print(label,e)
 else:raise AssertionError(label)
c=recognize(f);raw=read(w/'hash_capture.raw')
frame=next(f for f in frames((w/'hash_capture.log').read_text()) if f[0]=='hash_key')
for label,idx,row in [('foreign entry',0,op(10,l=33)),('raw store',89,op(24,5,7,disp=-16)),('raw cast width',56,op(1,1,imm=65535))]:
 a=raw.copy();a[idx]=row
 try:lower(a,frame,c)
 except ValueError as e:print(label,e)
 else:raise AssertionError(label)
print('9 refusal tests; abstract only')
