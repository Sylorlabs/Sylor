from pathlib import Path
import struct,json,sys
w=Path(__file__).resolve().parent;b=w/'zag-poc'
def rows(src,role):
 p=b/f'{src}-{role}-unchecked.records.raw'
 if not p.exists():p=b/f'{src}-{role}.records.raw'
 return list(struct.iter_unpack('<6q',p.read_bytes()))
def op(k,d=0,s=0,disp=0):return (k,d,s,0,disp,-1)
out={}
for src in ('frame_probe','huffman_probe','http1_wire','zlib_wire','path_append_probe','path_probe','refusal_probe','shadow_probe','t23_sret_recursion','t45_struct_in_union_in_struct','t10_union_slice','repr_c_xbutton_event','driver_layout_x86_arm','http_clock','huffman_clock'):
 a=rows(src,'off');z=rows(src,'on');i=j=0;g=[];active={};label=None
 while i<len(a) and j<len(z):
  if a[i]==z[j]:
   q=a[i]
   if q[0]==0:label=q[5]
   if q[:2]==(7,5) and i+1<len(a) and a[i+1][:3]==(2,5,4):active={}
   if q[:3]==(24,5,0):active.pop(q[4],None)
   i+=1;j+=1;continue
  if i>0 and a[i-1]==z[j-1] and a[i-1][:3]==(25,0,5) and a[i][:3]==(24,5,0):
   base=a[i-1][4];slot=a[i][4]
   assert slot<base<0 and slot%8==0 and base%8==0,(src,slot,base)
   group={'base':base,'scratch':slot,'raw_off_record':i,'nearest_preceding_label':label,'offsets':[]}
   active[slot]=group;g.append(group);i+=1;continue
  if i+1<len(a) and a[i][:3]==(23,1,5) and a[i][4] in active and a[i+1][:3]==(24,1,0):
   group=active[a[i][4]];off=a[i+1][4]
   assert off>=0 and off%8==0 and z[j]==op(24,5,0,group['base']+off),(src,i,j,a[i:i+2],z[j])
   assert group['base']+off<0
   group['offsets'].append(off);i+=2;j+=1;continue
  raise AssertionError((src,i,j,a[i:i+5],z[j:j+5]))
 assert i==len(a) and j==len(z),(src,i,j,len(a),len(z))
 assert len(a)-len(z)==sum(1+len(x['offsets']) for x in g)
 out[src]=dict(removed_setup_spills=len(g),removed_destination_reloads=sum(len(x['offsets']) for x in g),groups=g)
assert [len(x['offsets']) for x in out['frame_probe']['groups']]==[5,5]
assert [len(x['offsets']) for x in out['huffman_probe']['groups']]==[8]
assert [len(x['offsets']) for x in out['path_append_probe']['groups']]==[3]
assert [len(x['offsets']) for x in out['shadow_probe']['groups']]==[2]
assert [len(x['offsets']) for x in out['huffman_clock']['groups']]==[8]
assert [len(x['offsets']) for x in out['http_clock']['groups']]==[4,4]
for x in ('refusal_probe','t23_sret_recursion','t45_struct_in_union_in_struct','t10_union_slice','repr_c_xbutton_event','driver_layout_x86_arm'):
 assert out[x]['removed_setup_spills']==0
print(json.dumps(out,indent=2))
