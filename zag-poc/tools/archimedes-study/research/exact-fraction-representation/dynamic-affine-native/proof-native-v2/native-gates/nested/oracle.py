from fractions import Fraction
from random import Random
from itertools import product
import math,json
rng=Random(0x688b12)
MIN=-(1<<31); MAX=(1<<31)-1
rows=[(x,)*8 for x in (MIN,-8,-1,0,1,7,MAX)]
rows += [(a,b,c,0,3,-4,g,h) for a,b,c,g,h in product((MIN,0,MAX),repeat=5)]
rows += [tuple(rng.randint(MIN,MAX) for _ in range(8)) for _ in range(96)]
for xs in rows:
 a,b,c,d,e,f,g,h=xs
 expected=[1+math.ceil(Fraction(a-2*b+3*c-4*d+5*e-6*f+7*g-8*h-9,17)),
           13*a+h+math.ceil(Fraction(a,11)+Fraction(g,7)),math.ceil(Fraction(-b,5))]
 print(json.dumps({'argv':list(map(str,xs)),'expected':expected}))
