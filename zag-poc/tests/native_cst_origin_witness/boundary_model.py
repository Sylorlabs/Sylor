"""Independent linear/sorted boundary comparison; no native or parser dependency."""
from bisect import bisect_right
import random
from parser_seam import require


def token_query(tokens,start,end):
    # Independent linear oracle: the first end strictly after the query
    # start, then original gap/EOF behavior (not actual source line lexing).
    idx=next((i for i,t in enumerate(tokens) if t[1]>start),len(tokens))
    if idx==len(tokens):
        return (tokens[-1][2],tokens[-1][3],0) if tokens else (1,1,0)
    left,right,line,col=tokens[idx]
    return line,col+(start-left if left<=start<right else 0),int(left<end and right>start)


def joined_query(tokens,start,end,bad=False):
    ends=[t[1] for t in tokens]
    idx=bisect_right(ends,start)
    if idx==len(tokens):
        return (tokens[-1][2],tokens[-1][3],0) if tokens else (1,1,0)
    l,r,ln,col=tokens[idx]
    return ln,col+(start-l if l<=start<r else 0),int(l<=end if bad else l<end)


def bounded_model():
    samples=[[],[(2,5,1,3)],[(2,5,1,3),(9,12,4,7)],[(2,5,1,3),(5,7,2,4)]]
    rng=random.Random(49271)
    for _ in range(400):
        pos=0;rows=[]
        for i in range(rng.randrange(8)):
            pos+=rng.randrange(5);end=pos+rng.randrange(1,6)
            rows.append((pos,end,i+1,rng.randrange(1,13)));pos=end
        samples.append(rows)
    cases=0
    for ts in samples:
        for start in range(-1,26):
            for end in range(-1,26):
                a=token_query(ts,start,end);b=joined_query(ts,start,end)
                require(a==b,(ts,start,end,a,b))
                cases+=1
    t=samples[2]
    require(token_query(t,5,9)==(4,7,0),"half-open gap witness")
    require(joined_query(t,5,9,True)==(4,7,1),"inclusive-end mutant unexercised")
    require(token_query(t,6,10)==(4,7,1),"next token stale column witness")
    require(token_query(t,12,19)==(4,7,0) and token_query([],12,19)==(1,1,0),"EOF/empty witnesses")
    changed=[(2,5,1,3),(10,12,6,1)]
    require(token_query(t,5,10)!=(token_query(changed,5,10)),"stale different table witness")
    return {"independent_boundary_cases":cases,
            "negative_inclusive_end":[token_query(t,5,9),joined_query(t,5,9,True)],
            "changed_same_index_table":[token_query(t,5,10),token_query(changed,5,10)],
            "cold_no_tokens":[token_query([],12,19),0]}
