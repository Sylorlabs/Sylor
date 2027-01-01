"""Exact quotient-pair counts; multiply by disassembly sites, NOT counters."""
from model import cases,normalize_sign,LOW
from native_oracle import app_cases
from fractions import Fraction as F
import json
def count_pair(row):
 s,a,b=normalize_sign(*row[:2]);t,c,d=normalize_sign(*row[2:])
 if s!=t or not s or b==d or a==c or max(a,b,c,d)<=LOW:return 0,0
 total=equal=0
 while True:
  q,r=divmod(a,b);t,s=divmod(c,d);total+=1
  if q!=t:return total,equal
  equal+=1
  if not r or not s:return total,equal
  a,b,c,d=b,r,d,s
def sum_pairs(rows):
 sums=[0,0]
 for row in rows:
  a,b=count_pair(row);sums[0]+=a;sums[1]+=b
 return dict(quotient_pairs=sums[0],equal_pairs=sums[1],old_DIV_assuming_same_path=4*sums[0],new_DIV_assuming_same_path=2*sums[0],new_residual_IMUL=2*sums[1])
def run():
 result={"row_cmp":sum_pairs(r for _,r in cases())}
 for k,rows in app_cases():
  order=list(range(len(rows)));pairs=[]
  for i in range(1,len(rows)):
   key=order[i];j=i
   while j:
    prev=order[j-1];a,b=rows[prev],rows[key];pairs.append((*a[:2],*b[:2]))
    if F(*a[:2])<=F(*b[:2]):break
    order[j]=prev;j-=1
   order[j]=key
  result[k]=sum_pairs(pairs)
 return result
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
