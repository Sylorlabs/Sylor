from fractions import Fraction
from random import Random
from itertools import product
import json, math
rng=Random(0x58a112)
MIN=-(1<<31);MAX=(1<<31)-1
def expected(xs):
 a,b,c,d,e,f,g,h=xs
 return [math.ceil(Fraction(a,3)),math.ceil(Fraction(a,-7)),a*10**9+10**9,
   3,0,math.ceil(Fraction(2*a-b,17)),math.ceil(Fraction(a+2*b-3*c+4*d-5*e+6*f+7,13)),
   math.ceil(Fraction(g,7)),math.ceil(Fraction(a-2*b+3*c-4*d+5*e-6*f+7*g-8*h-9,17)),
   math.ceil(Fraction(g-h,7)),math.ceil(Fraction(a,11)),(abs(a)//3)*(-1 if a<0 else 1)]
rows=[(x,)*8 for x in (MIN,-8,-7,-4,-3,-2,-1,0,1,2,3,4,6,7,8,MAX)]
rows += [(x,y,0,3,-4,5,u,v) for x,y,u,v in product((MIN,0,MAX),repeat=4)]
rows += [tuple(rng.randint(MIN,MAX) for _ in range(8)) for _ in range(160)]
for xs in rows: print(json.dumps({'argv':list(map(str,xs)),'expected':expected(xs)}))
