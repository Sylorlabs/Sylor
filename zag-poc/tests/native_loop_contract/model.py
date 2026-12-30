"""Independent semantics checks. No native timing / proof of arbitrary pointers."""
import random,itertools,re,json
def reference(b):
 trace=[];bad=(0,0)
 def get(i):trace.append(i);return b[i]
 if not b:return bad,trace
 neg=int(get(0)==45);i=neg
 if i>=len(b) or get(i)==43:return bad,trace
 if get(i)==48 and (i+1<len(b) or neg):return bad,trace
 v=0
 while i<len(b):
  ch=get(i)
  if ch<48 or ch>57:return bad,trace
  v=v*10+ch-48
  if v>2147483648:return bad,trace
  i+=1
 if neg:return (-v,1),trace
 return ((v,1) if v<=2147483647 else bad),trace
def candidate(b,extent):
 trace=[];bad=(0,0)
 def get(i):trace.append(i);return b[i]
 if not b:return bad,trace
 neg=int(get(0)==45);i=neg
 if i>=len(b) or get(i)==43:return bad,trace
 if get(i)==48 and (i+1<len(b) or neg):return bad,trace
 # Prefix unchanged; candidate's loop rule consumes at most 10 digits
 # for feasible extents, never uses i32 tentative arithmetic.
 if extent and len(b)-i>10:return bad,trace
 v=0;cursor=i
 while i<len(b):
  assert 0<=i<len(b) and cursor==i
  d=get(cursor)-48
  if d<0 or d>9:return bad,trace
  v=v*10+d
  assert 0<=v<=21474836489 if not extent else 0<=v<=9999999999
  if not extent and v>2147483648:return bad,trace
  i+=1;cursor+=1
 if v>2147483648:return bad,trace
 if neg:return (-v,1),trace
 return ((v,1) if v<=2147483647 else bad),trace
def oracle(b):
 if not re.fullmatch(rb'(?:0|-?[1-9][0-9]*)',b):return (0,0)
 n=int(b)
 return (n,1) if -2**31<=n<=2**31-1 else (0,0)
rng=random.Random(81519)
cases=[bytes(x) for n in range(6) for x in itertools.product(b'019-+x\x00\xff',repeat=n)]
for seed in [b'',b'0',b'1',b'-1',b'123456789',b'2147483647',b'-2147483648',b'4294967296',b'12345678901',b'9'*30]:
 for pos in range(len(seed)+1):
  cases.extend(seed[:pos]+bytes([x])+seed[pos+1:] for x in range(256))
cases += [str(n).encode() for edge in (-2**31,-10**9,-1,0,1,10**9,2**31) for n in range(edge-512,edge+513)]
cases += [bytes(rng.randrange(256) for _ in range(rng.randrange(32))) for _ in range(10000)]
fewer=more=0
for b in cases:
 a,t=reference(b);x,u=candidate(b,False);y,v=candidate(b,True)
 assert a==x==y==oracle(b) and t==u
 fewer+=len(v)<len(t);more+=len(v)>len(t)
# For 10-digit invalid values, delayed overflow can read only up to 10
# digits; some previously failing early suffixes can be read more. Record it.
print(json.dumps(dict(cases=len(cases),loop_exact_read_trace=len(cases),extent_same_results=len(cases),extent_fewer_read_cases=fewer,extent_more_read_cases=more,wrap_witness='4294967296'),indent=2))
