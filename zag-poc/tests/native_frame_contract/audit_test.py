"""Synthetic metadata and IR only; no malformed native executable."""
from audit import observe
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return k,d,s,imm,disp,l
def raw(body,frame=32):
    return [op(0,l=1),op(7,5),op(2,5,4),op(27,4,imm=frame),*body,op(0,l=2),op(2,4,5),op(8,5),op(17)]
def event(body,extra=(),frame=32,final=3):
    p=raw(body,frame)
    ev=[(1,0,-8,1,1),(1,1,-24,2,0),*extra,(6,final,3,frame,frame),(7,final,len(p),frame,0)]
    return observe(['witness',1,0,ev],p)
body=[op(24,5,0,disp=-8),op(25,0,5,disp=-24),op(23,1,5,disp=-8),op(25,0,5,disp=-16)]
ok=event(body)
assert ok['blocked']==[[-8,2,1,1]] and ok['stats']['interior_leas']==1 and not ok['refusals']
assert event(body+[op(25,0,5,disp=-8)])['blocked']==[]
assert event(body+[op(97,0,5,disp=-8)])['blocked']==[]
assert event(body+[op(87,5,0,disp=-8)])['refusals']['unowned_direct_span']==1
assert event(body+[op(23,0,5,disp=-12)])['refusals']['unowned_direct_span']==1
assert event(body+ [op(25,0,5,disp=-32)])['refusals']['lea_without_owner']==1
assert event(body,[(2,0,-8,2,1)])['refusals']['reuse_view_mismatch']==1
assert event(body,[(2,0,-8,1,0)])['refusals']['reuse_view_mismatch']==1
assert event(body,[(5,3,-32,0,0)])['refusals']['rebind_unknown']==1
assert event(body+[op(157,0,5,disp=-8)])['refusals']['unmodeled_vector_frame_operand']==1
assert event(body,frame=16)['refusals']['final_outside_frame']==1
ok=event(body,[(3,3,-32,1,0),(4,1,4,2,0),(5,4,-32,0,0)],final=4)
assert not ok['refusals'] and ok['stats']['scope_retirements']==1 and ok['stats']['rebindings']==1
print('12 observation checks passed; no authorization to promote')
