#!/usr/bin/env python3
"""Independent exact row oracle + explicit binary64 diagnostic controls."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

if not __debug__:
    raise SystemExit("assertion checking must be enabled")
P = Path(__file__).resolve().parent
cases = json.loads((P / "cases.json").read_text())

def ceil(x):
    return -(-x.numerator // x.denominator)

def expected_rows(start):
    for sc, c in enumerate(cases):
        rate, bpm, subdiv, last = (c[n] for n in ('rate','bpm','subdiv','last'))
        divisor = bpm * subdiv
        step = Fraction(rate * 30, divisor)
        # Exact script's independent oracle: arbitrary-precision Fraction + ceiling.
        # No emitted quotient/remainder reduction or compiler result reused.
        nearest_half_up = (step + Fraction(1, 2)).numerator // (step + Fraction(1, 2)).denominator
        for k in range(start, last + 1):
            pos = step * k
            frame = ceil(pos)
            block, offset = divmod(frame, 127)
            seconds = math.ceil((float(k) * (30.0 / float(divisor))) * float(rate))
            frames = math.ceil(float(k) * ((float(rate) * 30.0) / float(divisor)))
            rounded = k * nearest_half_up
            for copy in range(2 if k % 11 == 0 else 1):
                yield (sc, sc * 1000000 + 2 * k + copy, k, frame, block, offset,
                       frame, seconds, frames, rounded), pos

def check(start, output):
    text = None if output is None else output.read_text().splitlines()
    idx = 0
    totals = []
    witnesses = []
    mismatches = []
    for row, exact_pos in expected_rows(start):
        sc, event, k, frame, block, offset, manual, sec, frm, rnd = row
        if sc == len(totals):
            totals.append(dict(events=0,distinct_k=0,exact_integral=0,strictly_below=0,
                               block_boundary=0,colliding_events=0,seconds_first_different=0,
                               frames_first_different=0,rounded_tick_different=0,
                               max_seconds_error=0,max_frames_error=0,max_rounded_error=0,
                               previous_frame=None,previous_id=None))
        t = totals[sc]
        if text is not None:
            actual = tuple(map(int,text[idx:idx+10]))
            assert actual[:7] == row[:7], ("exact/ID/block/control mismatch", idx, row, actual)
            if actual[7:] != row[7:]:
                mismatches.append(dict(event=event, expected=row[7:], observed=actual[7:]))
            sec, frm, rnd = actual[7:]; idx += 10
        assert frame-1 < exact_pos <= frame
        assert 0 <= offset < 127 and block*127+offset == frame
        if t['previous_frame'] is not None:
            assert frame >= t['previous_frame'] and event > t['previous_id']
            t['colliding_events'] += frame == t['previous_frame']
        t['previous_frame'], t['previous_id'] = frame, event
        t['events'] += 1
        t['distinct_k'] += not(event&1)
        t['exact_integral'] += exact_pos.denominator==1
        t['strictly_below'] += exact_pos.denominator!=1
        t['block_boundary'] += offset==0
        for name,val in [('seconds',sec),('frames',frm),('rounded',rnd)]:
            t[{'seconds':'seconds_first_different','frames':'frames_first_different',
               'rounded':'rounded_tick_different'}[name]] += val != frame
            m='max_'+name+'_error';t[m]=max(t[m],abs(val-frame))
        # Directed witnesses: drift, binary64 boundary, dense adjacent tick crossings.
        if event%2==0 and ((sc,k) in {(0,41),(1,3),(2,137),(3,127),
                   (4,10495),(4,10496),(4,10497),(5,16383),(5,16384),(5,16385)}):
            witnesses.append(dict(scene=sc,k=k,exact_position=str(exact_pos),
                                  frame=frame,block=block,offset=offset,manual=manual,
                                  seconds_first=sec,frames_first=frm,rounded_tick=rnd))
    if text is not None:
        assert idx == len(text), ("extra/missing output",idx,len(text))
    for t in totals:
        del t["previous_frame"];del t["previous_id"]
    a=sum(t["events"] for t in totals)
    return dict(scope="model only" if text is None else "actual native output differential",
                start=start,events=a,actual_exact_output_checks=0 if text is None else a*7,
                actual_approx_control_checks=0 if text is None else a*3,
                approximate_control_mismatches=len(mismatches),
                first_approx_control_mismatches=mismatches[:10],
                per_scene=totals,witnesses=witnesses,
                actual_output_sha256=None if output is None else hashlib.sha256(output.read_bytes()).hexdigest())

if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--start",type=int,default=0,choices=range(4))
    ap.add_argument("--actual",type=Path)
    a=ap.parse_args()
    result=check(a.start,a.actual)
    print(json.dumps(result,indent=2))
    if result['approximate_control_mismatches']:
        raise SystemExit("approximate control not equivalent to declared IEEE operation sequence")
