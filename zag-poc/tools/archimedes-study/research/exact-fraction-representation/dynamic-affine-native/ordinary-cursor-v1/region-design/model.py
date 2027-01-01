"""Independent SOURCE-ONLY legality model; no compiler or native timing."""
import random,json
I32MAX=(1<<31)-1; U64=(1<<64)-1

def wrap(v,n):return ((v+(1<<(n-1)))%(1<<n))-(1<<(n-1))
def run_source(rows,coeff,bias,d,signed_bits=32,initial=0):
    # ordered reads and ordered scalar operations; exact ceiling rational.
    events=[];total=initial;absolute=0
    for i,row in enumerate(rows):
        vals=[]
        for k,x in enumerate(row):events.append((i*len(row)+k,signed_bits//8));vals.append(wrap(x,signed_bits))
        if coeff is None:v=vals[0]
        else:v=-((-sum(c*x for c,x in zip(coeff,vals))-bias)//d)
        total=wrap(total+v,64);absolute=wrap(absolute-v if v<0 else absolute+v,64)
    return total,absolute,events

def fast(rows,coeff,bias,d,signed_bits=32,initial=0):
    width=signed_bits//8;stride=len(rows[0])*width if rows else width;cur=0;events=[];total=initial;absolute=0;remaining=len(rows)
    while remaining:
        row=rows[cur//stride];num=bias
        for k,x in enumerate(row):
            events.append(((cur+k*width)//width,width));signed=wrap(x,signed_bits)
            num=(signed if coeff is None else num+signed*coeff[k])
        if coeff is None:v=num
        else:
            q=(abs(num)//d)*(1 if num>=0 else -1);r=num-q*d;v=q+(r>0)
        total=wrap(total+v,64);absolute=wrap(absolute-v if v<0 else absolute+v,64)
        remaining-=1
        if remaining:cur+=stride
    return total,absolute,events

def guard(base,n,s,k,width,slots,initial=0):
    # conservative positive affine `s*i+k`; guard every intermediate as well in actual matcher.
    if initial!=0:return 'fallback'
    if n<=0:return 'skip'
    if n>I32MAX or s<=0 or k<0 or s*(n-1)+k>I32MAX:return 'fallback'
    span=(s*(n-1)+k+1)*width
    if base==0 or base%width or span>U64-base:return 'fallback'
    end=base+span
    if any(base<hi and lo<end for lo,hi in slots):return 'fallback'
    return 'cursor'

def main():
 rng=random.Random(0x52c17);cases=0;loads=0
 for coefficient,bias,den,width in [([2000,1600,1],0,48000,32),([7,-13,0],-41,23,32),([0,0,-1],5,3,32),(None,0,1,64)]:
  for n in (0,1,2,3,17,31,129):
   for rep in range(60):
    rows=[[rng.choice([-(1<<(width-1)),(1<<(width-1))-1,-1,0,1,rng.getrandbits(width)]) for _ in range(len(coefficient or [0]))]for _ in range(n)]
    initial=rng.choice([0,(1<<63)-1,-(1<<63),rng.randrange(-(1<<63),(1<<63))]);a=run_source(rows,coefficient,bias,den,width,initial);b=fast(rows,coefficient,bias,den,width,initial);assert a==b,(a,b);cases+=1;loads+=len(a[2])
 tests=[('negative',0,-1,3,2,4,[],0,'skip'),('zero_null',0,0,3,2,4,[],0,'skip'),('one',4096,1,3,2,4,[],0,'cursor'),('limit',4096,715827882,3,2,4,[],0,'cursor'),('limit_plus1',4096,715827883,3,2,4,[],0,'fallback'),('null_positive',0,1,3,2,4,[],0,'fallback'),('misaligned',4097,1,3,2,4,[],0,'fallback'),('pointer_wrap',U64-3,1,3,2,4,[],0,'fallback'),('overlap_middle',4096,3,3,2,4,[(4110,4118)],0,'fallback'),('adjacent',4096,1,3,2,4,[(4108,4116)],0,'cursor'),('before_overlap',4096,1,3,2,4,[(4092,4100)],0,'fallback'),('nonzero_start',4096,1,3,2,4,[],1,'fallback'),('count_i32max_single',4096,I32MAX,1,0,8,[],0,'cursor'),('count_overflow',4096,I32MAX+1,1,0,8,[],0,'fallback')]
 for name,base,n,s,k,w,slots,i,want in tests:assert guard(base,n,s,k,w,slots,i)==want,name
 # Offset-only proof is not sufficient: final identity but intermediate overflows i32.
 i=I32MAX;coef=2;assert wrap(i*coef,32)==-2 and i*coef>I32MAX
 # Evaluator ordering: zero coefficient still needs the original read, unlike standalone pure leaf's unused value.
 assert run_source([[3,17,5]],[0,0,-1],5,3)[2]==[(0,4),(1,4),(2,4)]
 print(json.dumps({'model_only':True,'exact_cases':cases,'ordered_load_events':loads,'guard_cases':len(tests),'intermediate_overflow_falsifier':True,'zero_coefficient_read_falsifier':True},indent=2))
if __name__=='__main__':main()
