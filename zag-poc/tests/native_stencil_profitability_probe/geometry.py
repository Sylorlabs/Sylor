#!/usr/bin/env python3
"""Count existing source-plan updates, not cycles. Only --census needs NumPy."""
import argparse
import json

FLOORS = (25, 50, 75, 90)
EXAMPLES = {
    "repeat-nearly-full": (4, 24, 1, 1, 1),
    "substantial-but-tiny": (4, 1, 1, 1, 1),
    "weak-existing-holdout": (9, 24, 4, 4, 1),
    "strong-center-only-tiny": (6, 2, 2, 2, 0),
    "clipped-mid-small": (16, 12, 1, 1, 1),
    "clipped-mid-ambiguous": (24, 24, 1, 1, 1),
    "clipped-mid-large": (32, 24, 1, 1, 1),
    "published-center": (256, 24, 128, 128, 1),
    "published-near-edge": (256, 24, 2, 253, 1),
    "max-geometry": (512, 24, 256, 256, 1),
}


def within(top, base, floor):
    return 100 * top <= (100 - floor) * base


def counts(n, t, x, y, rad):
    """Matches guarded plan.py:197–230 (r=rad*[0..t-1], init t*rad)."""
    assert 4 <= n <= 512 and 1 <= t <= 24
    assert 1 <= x <= n - 2 and 1 <= y <= n - 2 and rad in (0, 1)
    distance = lambda a, l, u, r: 1 + min(r, a-l) + min(r, u-a)
    def area(k, l=1, u=n-2):
        r = k*rad
        return distance(x,l,u,r) * distance(y,l,u,r)
    base = t * (n-2)**2
    exact = sum(area(k) for k in range(t))
    h = t//2
    unclipped = t if rad == 0 else t*(4*t*t-1)//3
    u0 = min(unclipped, t*area(t-1))
    u2 = min(u0,(h*area(h-1) if h else 0)+(t-h)*area(t-1))
    lower = h + (t-h)*area(h)
    assert lower <= exact <= u2 <= u0 <= base
    init = area(t,0,n-1)
    decode = area(t)
    return dict(full=base, rectangle=exact, upper_one=u0, upper_two=u2,
                lower_two=lower, init_full=n*n, init_rect=init,
                decode_full=(n-2)**2, decode_rect=decode,
                boundary_stores_full=2*(n*n-(n-2)**2),
                boundary_stores_rect=2*(init-decode),
                existing_clip_helper_calls=4*(t+1),
                removed_pct=round(100*(base-exact)/base,6),
                floors={p:{"upper_one":within(u0,base,p),
                            "upper_two":within(u2,base,p),
                            "exact":within(exact,base,p),
                            "two_bounds_needs_exact":within(lower,base,p)
                            and not within(u2,base,p)} for p in FLOORS})


def examples():
    data={name:counts(*a) for name,a in EXAMPLES.items()}
    for name,exp in {
        "repeat-nearly-full":(96,93,4,4),
        "substantial-but-tiny":(4,1,4,4),
        "weak-existing-holdout":(1176,1064,49,49),
        "strong-center-only-tiny":(32,2,16,1),
        "clipped-mid-small":(2352,650,196,169),
        "clipped-mid-ambiguous":(11616,4763,484,484),
        "published-center":(1548384,18424,64516,2401),
        "published-near-edge":(1548384,5521,64516,676)
    }.items():
        row=data[name]
        assert tuple(row[k] for k in ("full","rectangle","decode_full","decode_rect")) == exp, (name,row,exp)
    return data


def census(max_n=512):
    """Exhaust full current geometric domain by clipped-distance equivalence.
    Axis coordinates k and L+1-k yield the same length at all radii.
    Nearest edge d>=24 is one class since update radius<=23, init<=24.
    Axis weights reconstruct all actual coordinates, not a workload prior.
    """
    import numpy as np
    rs=np.arange(25,dtype="int64")[:,None]
    summary={p:dict(proven_upper_one=0,proven_upper_two=0,proven_exact=0,
                    proven_refused_lower_two=0,needs_exact_after_two_bounds=0)
             for p in FLOORS}
    total=saves=0
    center_only={p:0 for p in FLOORS}
    for L in range(2,max_n-1):
        mid=(L-1)//2
        d=np.arange(min(24,mid)+1,dtype="int64")
        weight=np.full(len(d),2,dtype="int64")
        if mid>=24:
            weight[-1]=L-48
        elif L%2:
            weight[-1]=1
        assert weight.sum()==L
        multiplicity=weight[:,None]*weight[None,:]
        span=1+np.minimum(rs,d)+np.minimum(rs,L-1-d)
        area=span[:,:,None]*span[:,None,:]
        prefix=area.cumsum(axis=0)
        def weighted(x):
            return int(multiplicity[x].sum())
        for t in range(1,25):
            f=t*L**2
            h=t//2
            actual=prefix[t-1]
            u0=np.minimum(t*area[t-1],t*(4*t*t-1)//3)
            u2=np.minimum(u0,(h*area[h-1] if h else 0)+(t-h)*area[t-1])
            lower=h+(t-h)*area[h]
            assert (lower<=actual).all() and (actual<=u2).all() and (u2<=u0).all() and (u0<=f).all()
            assert int(actual[0,0])==counts(L+2,t,1,1,1)["rectangle"]
            total+=L*L
            saves+=weighted(actual<f)
            for p in FLOORS:
                s=summary[p]
                limit=(100-p)*f
                no=100*lower>limit
                yes=100*u2<=limit
                s["proven_upper_one"]+=weighted(100*u0<=limit)
                s["proven_upper_two"]+=weighted(yes)
                s["proven_exact"]+=weighted(100*actual<=limit)
                s["proven_refused_lower_two"]+=weighted(no)
                s["needs_exact_after_two_bounds"]+=weighted(~(no|yes))
                if 100*t<=limit:
                    center_only[p]+=L*L
    assert total == 24*sum(L*L for L in range(2,max_n-1))
    for row in summary.values():
        assert row["proven_upper_two"]+row["proven_refused_lower_two"]+row["needs_exact_after_two_bounds"]==total
    return dict(max_n=max_n,geometries_per_radius=total,radius_one_positive_saving=saves,
                radius_one_by_floor=summary,radius_zero_exact_by_floor=center_only)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--census",action="store_true")
    a=ap.parse_args()
    d={"kind":"host model and geometry only, no native test or timing","examples":examples()}
    if a.census:
        d["domain_census"]=census()
        d["small_n_census"]=census(32)
    print(json.dumps(d,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
