import json
rows=groups=cells=0
for ny in range(3,46):
 for nx in range(3,71):
  for w in (2,4,8):
   for y in range(1,ny-1):
    seen=[];x=1
    while x+w<=nx-1:
     for dy,dx in [(0,0),(0,-1),(0,1),(-1,0),(1,0)]:
      lo=(y+dy)*nx+x+dx;hi=lo+w
      assert 0<=lo<hi<=nx*ny and (lo//nx)==(hi-1)//nx==y+dy
     seen+=list(range(x,x+w));groups+=1;x+=w
    seen+=list(range(x,nx-1));assert seen==list(range(1,nx-1))
    rows+=1;cells+=len(seen)
print(json.dumps(dict(shapes_and_widths=43*68*3,rows=rows,vector_groups=groups,cells=cells),indent=2))
