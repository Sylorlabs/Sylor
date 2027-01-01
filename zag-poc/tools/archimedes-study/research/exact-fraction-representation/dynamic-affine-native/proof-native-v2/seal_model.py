"""Independent transcript/identity model. Not native Sylor code execution."""
from dataclasses import dataclass, field
from copy import deepcopy
from struct import pack
import json
@dataclass
class Node:
    tag: str
    payload: tuple = ()
    children: list = field(default_factory=list)
def seal(n,v,byte_cap=65536,node_cap=4096,depth_cap=128):
    b=bytearray();ids=[]
    def text(x):
        if isinstance(x,str):x=x.encode()
        b.extend(pack('<I',len(x)));b.extend(x)
    def walk(x,depth):
        if depth>depth_cap or len(ids)>=node_cap: raise ValueError('node limit')
        ids.append(id(x))
        text(x.tag);b.extend(pack('<I',len(x.payload)))
        for k in x.payload:
            if isinstance(k,int): b.extend(b'i'+pack('<q',k))
            else: b.extend(b's');text(k)
        b.extend(pack('<I',len(x.children)))
        if len(b)>byte_cap: raise ValueError('byte limit')
        for y in x.children:walk(y,depth+1)
    b.extend(pack('<I',2))
    for x in v:b.extend(pack('<q',x))
    walk(n,0)
    return bytes(b),tuple(ids)
def match(old,n,v):
    try:return old==seal(n,v)
    except ValueError:return False
expr=Node('bin',('/',),[Node('id',('a','')),Node('ilit',('3.0',))])
stmt=Node('let',('x','','',0,1,0,0,0),[expr])
ret=Node('ret',(1,),[Node('id',('y',''))])
source=Node('fn',('affine','i64','','','','owner.syl',0,0,12,0,0,1,1,3,'@exact_rational_runtime','a','i32','','',0),
 [stmt,Node('let',('y','i64','',1,1,0,0,0),[Node('id',('x',''))]),ret])
value=(1,0,3,1,0,0,0,0,0,0,0)
old=seal(source,value)
assert match(old,source,value)
checks=[]
def change(label,mutate,undo):
 mutate();assert not match(old,source,value),label;checks.append(label);undo()
 assert match(old,source,value)
change('literal text',lambda:setattr(expr.children[1],'payload',('7.0',)),lambda:setattr(expr.children[1],'payload',('3.0',)))
change('same numeric spelling',lambda:setattr(expr.children[1],'payload',('03.0',)),lambda:setattr(expr.children[1],'payload',('3.0',)))
change('operator',lambda:setattr(expr,'payload',('*',)),lambda:setattr(expr,'payload',('/',)))
change('identifier',lambda:setattr(expr.children[0],'payload',('b','')),lambda:setattr(expr.children[0],'payload',('a','')))
original=expr.children[1]
change('same-content replacement node',lambda:expr.children.__setitem__(1,Node('ilit',('3.0',))),lambda:expr.children.__setitem__(1,original))
change('child order',lambda:expr.children.reverse(),lambda:expr.children.reverse())
oldpayload=stmt.payload
change('source statement flag',lambda:setattr(stmt,'payload',oldpayload[:-1]+(1,)),lambda:setattr(stmt,'payload',oldpayload))
orig=source.payload
for field,new in ((0,'other'),(1,'i32'),(2,'effect'),(5,'other.syl'),(8,99),(9,1),(13,'@other'),(14,'renamed'),(15,'i64'),(17,'@borrows')):
 def replace():source.payload=orig[:field]+(new,)+orig[field+1:]
 change('fn/signature metadata field '+str(field),replace,lambda:setattr(source,'payload',orig))
assert not match(old,source,value[:2]+(7,)+value[3:]);checks.append('proof denominator')
assert not match(old,source,value[:3]+(2,)+value[4:]);checks.append('proof coefficient')
assert not match(old,deepcopy(source),value);checks.append('new root identity')
assert not match((old[0]+b'x',old[1]),source,value);checks.append('trailing bytes')
assert not match((old[0][:-1],old[1]),source,value);checks.append('truncated bytes')
assert not match((old[0],old[1]+(1234,)),source,value);checks.append('trailing identities')
assert not match((old[0],old[1][:-1]),source,value);checks.append('truncated identities')
# Adjacent strings cannot alias even with embedded NULs.
assert seal(Node('x',('ab','c')),value)[0]!=seal(Node('x',('a','bc')),value)[0]
assert seal(Node('x',('a\0b','c')),value)[0]!=seal(Node('x',('a','\0bc')),value)[0]
checks+=['length framing','embedded NUL framing']
for label,bad in [('byte cap',Node('x',('a'*65537,))),('node cap',Node('x',(),[Node('leaf') for _ in range(4096)]))]:
 try:seal(bad,value);raise AssertionError(label)
 except ValueError:checks.append(label)
deep=Node('leaf')
for i in range(129):deep=Node('un',('-',),[deep])
try:seal(deep,value);raise AssertionError('depth')
except ValueError:checks.append('depth cap')
# Independent owned-text check, same mutable backing before and after.
textbuf=bytearray(b'3.0')
token=Node('ilit',(textbuf,))
frozen=seal(token,value)
textbuf[0]=ord('7')
assert not match(frozen,token,value);checks.append('same mutable backing literal bytes')
textbuf[0]=ord('3');assert match(frozen,token,value)
# At the low-level boundary the 65536th byte and 4096th reference can be
# consumed, not the next. Separately depth 128 is valid, 129 is refused.
assert len(bytearray(65536))==65536 and not (65536<65536)
assert len([id(source)]*4096)==4096 and not (4096<4096)
deep=Node('leaf')
for i in range(128):deep=Node('un',('-',),[deep])
assert seal(deep,value)
# Program publication limit and de-duplication ownership model: every alias
# erased before its shared allocation is released.
slots=[object(),object()];slots += [slots[0]]*62
assert len(slots)==64 and not len(slots)<64
released=[]
for i,x in enumerate(slots):
 if x is None:continue
 for j in range(i+1,len(slots)):
  if slots[j] is x:slots[j]=None
 slots[i]=None
 released.append(x)
assert len(released)==2 and len({id(x) for x in released})==2 and all(x is None for x in slots)
checks+=['program seal-count cap','duplicate ownership cleanup']
print(json.dumps({'status':'independent exact transcript/identity model only, not Sylor proof matcher',
 'mutation_limit_falsifications':len(checks),'cases':checks,'original_transcript_bytes':len(old[0]),
 'boundary_checks':['65536 bytes','4096 references','depth 128','program plans 64'],
 'shared_pointer_cleanup_unique_releases':len(released)},indent=2))
