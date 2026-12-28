#!/usr/bin/env python3
"""Independent finite-field binary64 oracle. No Sylor or Kintsura code invoked."""
import json
import struct


def word(v):
    return f"{struct.unpack('<Q', struct.pack('<d', v))[0]:016x}"


def lattice(n):
    return ((x, y) for y in range(n) for x in range(n))


def advance(depth, n, tension, rate, reverse=False):
    # Coordinates, separate disjoint maps, ordered operations (not Laplacian
    # reassociation or net flux accumulation). Each Python operation rounds.
    pressure = {}
    for x, y in lattice(n):
        z = depth[x, y]
        curve = 0.0
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            q = (x+dx, y+dy)
            if q in depth:
                curve = curve + (z-depth[q])
        pressure[x,y] = z + tension*curve
    faces = []
    for x, y in lattice(n):
        a=(x,y)
        for b in ((x+1,y),(x,y+1)):
            if b not in depth or not (depth[a]>0.0 or depth[b]>0.0):
                continue
            delta=pressure[a]-pressure[b]
            if delta>0.0 and depth[a]>0.0:
                z=depth[a]
                transfer=min(0.24*z,rate*(delta-0.0)*z/(z+0.3))
            elif delta<0.0-0.0 and depth[b]>0.0:
                z=depth[b]
                transfer=0.0-min(0.24*z,rate*(0.0-delta-0.0)*z/(z+0.3))
            else:
                transfer=0.0
            faces.append((a,b,transfer))
    nxt = depth.copy()
    for a,b,transfer in (reversed(faces) if reverse else faces):
        nxt[a] = nxt[a] - transfer
        nxt[b] = nxt[b] + transfer
    return nxt


def sample(depth, n, x, y):
    x = max(0.0, min(float(n-1),x))
    y = max(0.0, min(float(n-1),y))
    x0,y0=int(x),int(y)
    x1,y1=min(n-1,x0+1),min(n-1,y0+1)
    rx,ry=x-x0,y-y0
    def mix(a,b,t):
        return a+(b-a)*t
    return mix(mix(depth[x0,y0],depth[x1,y0],rx),
               mix(depth[x0,y1],depth[x1,y1],rx), ry)


def config(seconds,tension):
    rate = 5.0*min(seconds,.25)/1.0
    count=1+int(rate*(1.0+8.0*tension)/.19)
    return count,rate/count


def plain(n,bump=None):
    a=dict.fromkeys(lattice(n),1.0)
    if bump is not None:
        a[bump]=2.0  # exact unit integer-center scatter: other terms are +0.
    return a


def main():
    ordered = dict(zip(lattice(4), [0.8984375,2.3203125,0.359375,2.1875,
               0.8203125,1.953125,1.3671875,3.5703125,
               3.265625,3.0078125,1.8984375,0.7734375,
               3.78125,0.1328125,2.5703125,1.421875]))
    cases=[
        ("uniform",9,plain(9),4.0,4.0,.01,.12,"3ff0000000000000"),
        ("two_away",9,plain(9,(6,4)),4.0,4.0,.01,.12,"3fefda30d640973d"),
        ("zero_tension",9,plain(9,(6,4)),4.0,4.0,.01,.0,"3ff0000000000000"),
        ("fractional",9,plain(9,(6,4)),4.25,4.5,.01,.12,"3ff01ee4282357ea"),
        ("clamped_corner",9,plain(9,(8,8)),8.5,8.5,.01,.12,"3ffe1b9a7d8d2248"),
        ("fp_order",4,ordered,2.0,1.0,.01,.12,"3ff896047ad32aed"),
        ("two_internal_substeps",9,plain(9,(8,4)),4.0,4.0,.025,.12,"3ff00022e69cb0af"),
    ]
    results={}
    for label,n,field,x,y,seconds,tension,expected in cases:
        count,rate=config(seconds,tension)
        stage=[]
        for _ in range(count):
            field=advance(field,n,tension,rate)
            stage.append(word(sample(field,n,x,y)))
        if stage[-1]!=expected:
            raise RuntimeError((label,stage,expected))
        results[label]={"hex":stage[-1],"decimal_word":int(stage[-1],16),"each_substep_hex":stage,
                        "internal_substeps":count,"per_substep_rate":rate}
    reversed_word=word(sample(advance(ordered,4,.12,.05,reverse=True),4,2.0,1.0))
    assert reversed_word=="3ff896047ad32aec"
    assert results["two_internal_substeps"]["each_substep_hex"]==["3ff0000000000000","3ff00022e69cb0af"]
    native_stdout=[r["decimal_word"] for r in results.values()]
    print(json.dumps({"kind":"model_only","cases":results,"reversed_order_control":reversed_word,
                      "expected_native_stdout_signed_words":native_stdout},indent=2))


if __name__ == "__main__":
    main()
