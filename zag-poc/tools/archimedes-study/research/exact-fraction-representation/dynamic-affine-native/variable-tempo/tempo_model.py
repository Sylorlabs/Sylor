#!/usr/bin/env python3
"""Exact tempo mapping, source-only research. No compiler/native/timing execution."""
from typing import NamedTuple
from fractions import Fraction
import argparse
import hashlib
import json
import math
from pathlib import Path

MAX = (1 << 63) - 1
ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("assertions must stay enabled")

class TempoMap(tuple):
    """Owned immutable snapshot; store only exact immutable primitive fields.

    API takes a tuple of (integer tick, exact Fraction) tuples. Fraction
    components are copied into integer triples so even private mutation of a
    caller-owned Fraction cannot alter this snapshot. No external plan input.
    """
    __slots__=()
    def __new__(cls,version,rate,ppq,horizon,changes):
        if cls is not TempoMap or type(changes) is not tuple:
            raise ValueError("tempo changes must be an immutable tuple")
        records=[]
        for entry in changes:
            if type(entry) is not tuple or len(entry)!=2 or type(entry[1]) is not Fraction:
                raise ValueError("each change requires an exact (tick,Fraction) tuple")
            t,bpm=entry
            records.append((t,bpm.numerator,bpm.denominator))
        snapshot=tuple.__new__(cls,(version,rate,ppq,horizon,tuple(records)))
        checked_map(snapshot)
        return snapshot
    @property
    def version(self):return self[0]
    @property
    def rate(self):return self[1]
    @property
    def ppq(self):return self[2]
    @property
    def horizon(self):return self[3]
    @property
    def records(self):return self[4]
    @property
    def changes(self):
        # Read-only view materializes fresh Fraction objects; internal map
        # identity/content consists only of immutable integer records.
        return tuple((t,Fraction(n,d)) for t,n,d in self.records)

class Segment(NamedTuple):
    # Store plan arithmetic inputs in immutable primitive fields too; don't
    # retain externally mutable Fraction object references in plan authority.
    start: int
    end: int
    bpm_n: int
    bpm_d: int
    prefix_n: int
    prefix_d: int
    slope_n: int
    slope_d: int
    D: int
    P: int
    A: int
    q0: int
    r0: int
    qstep: int
    rstep: int
    admitted: bool
    reason: str
    @property
    def bpm(self):return Fraction(self.bpm_n,self.bpm_d)
    @property
    def prefix(self):return Fraction(self.prefix_n,self.prefix_d)
    @property
    def slope(self):return Fraction(self.slope_n,self.slope_d)

def checked_map(m):
    # Revalidate in trusted factory/build even if someone uses a lower-level
    # tuple constructor instead of TempoMap.__new__. Booleans are not numbers.
    if type(m) is not TempoMap or len(m)!=5:
        raise ValueError("invalid tempo snapshot")
    version,rate,ppq,horizon,records=m
    if not (type(version) is str and version and type(rate) is int and type(ppq) is int
            and type(horizon) is int and 0<rate<=MAX and 0<ppq<=MAX
            and 0<=horizon<=MAX and type(records) is tuple and records):
        raise ValueError("invalid rate/PPQ/horizon/origin")
    previous=-1
    for j,record in enumerate(records):
        if type(record) is not tuple or len(record)!=3:
            raise ValueError("invalid immutable tempo change")
        t,n,d=record
        if not (type(t) is int and type(n) is int and type(d) is int
                and (j>0 or t==0) and previous<t<=horizon
                and 0<n<=MAX and 0<d<=MAX and math.gcd(n,d)==1):
            raise ValueError("invalid tempo time/order/domain")
        previous=t

def build(m):
    checked_map(m)
    p = Fraction(0)
    segs = []
    changes=m.changes
    for j,(start,bpm) in enumerate(changes):
        end = changes[j+1][0] if j+1<len(changes) else m.horizon
        slope = Fraction(m.rate*60,m.ppq)/bpm
        D = math.lcm(p.denominator,slope.denominator)
        P = p.numerator*(D//p.denominator)
        A = slope.numerator*(D//slope.denominator)
        # Include next boundary (even if emitted by next segment). All terms
        # nonnegative and monotone, so this bounds every prefix update.
        last=P+(end-start)*A
        admitted = 0<D<=MAX and 0<=P<=MAX and 0<A<=MAX and last<=MAX
        why = "admitted" if admitted else ("basis-overflow" if D>MAX else "scaled-prefix/horizon-overflow")
        q0,r0=divmod(P,D); qstep,rstep=divmod(A,D)
        segs.append(Segment(start,end,bpm.numerator,bpm.denominator,p.numerator,p.denominator,slope.numerator,slope.denominator,D,P,A,q0,r0,qstep,rstep,admitted,why))
        p += (end-start)*slope
    return tuple(segs)

def whole(q,r):
    assert q>=0 and r>=0
    c=q+(r!=0)
    if c>MAX:
        raise OverflowError("whole frame exceeds signed i64; never wrap")
    return c

def oracle(m,t,c):
    if type(t) is not int or not 0<=t<=m.horizon:
        raise ValueError("event tick out of map")
    # Independent exact scan over original timeline. No common-basis or
    # cached prefix used. Count actual source-level Fraction accumulation calls.
    p=Fraction()
    changes=m.changes
    for j,(a,bpm) in enumerate(changes):
        c["scan_segments"]+=1
        if t<a: break
        end=changes[j+1][0] if j+1<len(changes) else m.horizon
        d=min(t,end)-a
        p += Fraction(d*m.rate*60,m.ppq)/bpm
        c["fraction_accumulations"]+=1
        if t<end or j+1==len(changes): break
    return p

def approximate(m,t):
    # Deliberately explicit seconds-first ordered positive binary64 terms.
    # This is a separate numeric policy, not a correct exact alternative.
    seconds=0.0
    changes=m.changes
    for j,(a,bpm) in enumerate(changes):
        if t<a: break
        end=changes[j+1][0] if j+1<len(changes) else m.horizon
        d=min(t,end)-a
        seconds += (float(d)/float(m.ppq)*60.0)/float(bpm)
        if t<end or j+1==len(changes): break
    v=seconds*float(m.rate)
    return math.floor(v),math.ceil(v)

class Cursor:
    __slots__=("_authority","_phase","_j","_tick","_q","_r","_stat","_last")
    def __setattr__(self,name,value):
        if name in ("_authority","_phase") and hasattr(self,name):
            raise AttributeError("tempo cursor authority is immutable")
        object.__setattr__(self,name,value)
    def __delattr__(self,name):
        if name in ("_authority","_phase"):raise AttributeError("tempo cursor authority is immutable")
        object.__delattr__(self,name)
    @property
    def j(self):return self._j
    @property
    def tick(self):return self._tick
    @property
    def stat(self):return self._stat.copy()
    def __init__(self,m,phase):
        # The sole normal constructor accepts a validated immutable map and
        # internally builds its exact plan. No plan splice or external graph.
        if type(phase) is not bool:
            raise ValueError("phase selection must be bool")
        self._authority=(m,build(m)); self._phase=phase; self._j=0
        self._tick=None; self._q=self._r=0
        self._stat={k:0 for k in ("advances","phase_resets","duplicates_reused","divrem_requests",
                                "single_tick_carries","integer_step_no_div","exact_big_fallback")}
        self._last=None
    def query(self,m,t):
        # Exact immutable snapshot identity, covering map version and content,
        # not version string by itself. Mutation requires a fresh plan/cursor.
        snapshot,segs=self._authority
        if m is not snapshot: raise ValueError("stale/different tempo snapshot")
        if type(t) is not int or not 0<=t<=m.horizon:
            raise ValueError("event tick out of range")
        if self._tick is not None and t<self._tick:
            raise ValueError("stream must be chronologically ordered")
        if self._last is not None and t==self._tick:
            self._stat["duplicates_reused"]+=1
            return self._last
        # Keep the previous cursor and counters intact if this event refuses.
        old=self._j;j=old;stat=self._stat.copy()
        while j+1<len(segs) and segs[j+1].start<=t:
            j+=1;stat["advances"]+=1
        s=segs[j]
        if not s.admitted:
            # Exact arbitrary precision fallback for this model only. Native
            # bounded source route must refuse if exact fallback unavailable.
            p=s.prefix+(t-s.start)*s.slope
            q,r=divmod(p.numerator,p.denominator)
            stat["exact_big_fallback"]+=1
        else:
            if not self._phase or self._tick is None or j!=old:
                q0,r0=s.q0,s.r0
                origin=s.start
                if self._phase:stat["phase_resets"]+=1
            else:
                origin=self._tick;q0,r0=self._q,self._r
            d=t-origin
            assert d>=0
            q=q0+d*s.qstep
            residual=r0+d*s.rstep
            # Strongest direct comparator also uses duplicate and integer-step
            # paths and compare/sub when delta==1 FROM ITS prefix origin.
            if d==0 or s.rstep==0:
                carry=0;r=r0
                stat["integer_step_no_div"]+=1
            elif d==1:
                carry=int(residual>=s.D)
                r=residual-carry*s.D
                stat["single_tick_carries"]+=1
            else:
                carry,r=divmod(residual,s.D)
                stat["divrem_requests"]+=1
            q+=carry
            assert 0<=r<s.D and q*s.D+r==s.P+(t-s.start)*s.A
        result=(q,whole(q,r))
        self._j=j;self._stat=stat;self._tick=t;self._q=q;self._r=r;self._last=result
        return result

def ticks_for(m,kind):
    if kind=="stress":
        events=[i*m.horizon//37249 for i in range(37250)]
        for t,_ in m.changes[1:]:
            events += [t-1,t,t+1]
    elif kind=="dense":
        events=list(range(m.horizon+1))
        events += [i for i in range(0,m.horizon+1,11)]
    elif kind=="short":
        events=list(range(m.horizon+1))
        events += [i for i in range(0,m.horizon+1,11)]
    elif kind=="sparse":
        events=[0,1,2,3,10,m.horizon//2,m.horizon-1,m.horizon]
        for t,_ in m.changes[1:]:
            events += [t-1,t,t+1,t]
    else: raise ValueError(kind)
    # IDs retain original arrival order within equal timestamp.
    return sorted(enumerate(events),key=lambda e:e[1])

def cases():
    def mk(v,r,ppq,h,changes):return TempoMap(v,r,ppq,h,tuple((a,Fraction(b)) for a,b in changes))
    rates=["123","127","149.5","90","140.25","150","97","120"]
    rootchanges=[]; at=0
    for k in range(64):
        rootchanges.append((at,rates[k%len(rates)]))
        at+=240+(k*7919)%12000
    return [
      (mk("coarse-A",44100,960,1500,[(0,"123"),(656,"127"),(1164,"150")]),"short"),
      (mk("coarse-B-edited",44100,960,1500,[(0,"123"),(655,"149.5"),(1164,"150")]),"short"),
      (mk("dense-A",48000,960*64,27800,[(0,"123"),(10496,"150"),(17000,"120"),(23100,"127")]),"dense"),
      (mk("root-64",48000,960,at,rootchanges),"stress"),
      (mk("large-basis",48000,960,1000,[(i,str(b)) for i,b in enumerate([101,103,107,109,113,127,131,137,139,149,151])]),"sparse"),
      (mk("scaled-prefix-overflow",48000,960,MAX//1000,[(0,"127")]),"sparse"),
    ]

def evaluate(m,kind):
    segs=build(m);phase=Cursor(m,True);direct=Cursor(m,False)
    counts={"scan_segments":0,"fraction_accumulations":0}
    stat=dict(events=0,integral=0,block_boundary=0,frame_collisions=0,
              approx_floor_wrong=0,approx_ceil_wrong=0,maximum_ceil_error=0,
              max_D=max(s.D for s in segs),max_scaled_end=max(s.P+(s.end-s.start)*s.A for s in segs))
    last_tick=None;last_id=None;last_frame=None;digest=hashlib.sha256();first_bad=[]
    for event_id,t in ticks_for(m,kind):
        p=oracle(m,t,counts);q=p.numerator//p.denominator;c=whole(q,p.numerator%p.denominator)
        assert phase.query(m,t)==direct.query(m,t)==(q,c)
        block,off=divmod(c,127);assert 127*block+off==c and c-1<p<=c
        if last_tick==t:assert event_id>last_id
        if last_frame is not None:
            assert c>=last_frame
            stat["frame_collisions"]+=c==last_frame
        last_tick,last_id,last_frame=t,event_id,c
        f64f,f64c=approximate(m,t)
        stat["approx_floor_wrong"]+=f64f!=q
        stat["approx_ceil_wrong"]+=f64c!=c
        stat["maximum_ceil_error"]=max(stat["maximum_ceil_error"],abs(f64c-c))
        if (f64c!=c or f64f!=q) and len(first_bad)<6:
            first_bad.append(dict(tick=t,position=str(p),exact_floor=q,exact_ceil=c,approx_floor=f64f,approx_ceil=f64c))
        stat["events"]+=1;stat["integral"]+=p.denominator==1;stat["block_boundary"]+=off==0
        digest.update(f"{event_id},{t},{q},{c},{block},{off}\n".encode())
    stat["sha256"]=digest.hexdigest()
    stat["first_approx_disagreement"]=first_bad
    stat["basis_admitted"]=sum(s.admitted for s in segs)
    stat["basis_refused"]=len(segs)-stat["basis_admitted"]
    stat["refusal_reasons"]=[s.reason for s in segs if not s.admitted]
    stat["oracle"]=counts;stat["direct_prefix"]=direct.stat;stat["phase_cursor"]=phase.stat
    return stat

def boundary_model():
    bpms=[Fraction(s) for s in ["123","127","150","137","97","120","149.5","140.25"]]
    total=wrong_floor=wrong_ceil=0;first_floor=first_ceil=None
    for rate in (44100,48000,96000):
      for a in bpms:
       for b in bpms:
        if a==b:continue
        x=Fraction(rate*60,960)/a;y=Fraction(rate*60,960)/b
        for i in range(1,31):
         for j in range(1,31):
            ta=i*x.denominator;tb=j*y.denominator
            exact=i*x.numerator+j*y.numerator
            approx=((ta/960*60/float(a))+(tb/960*60/float(b)))*rate
            f=math.floor(approx);c=math.ceil(approx);total+=1
            if f!=exact:
                wrong_floor+=1
                if first_floor is None:first_floor=dict(rate=rate,a=str(a),b=str(b),ticksA=ta,ticksB=tb,exact=exact,approx=repr(approx),floor=f,ceil=c)
            if c!=exact:
                wrong_ceil+=1
                if first_ceil is None:first_ceil=dict(rate=rate,a=str(a),b=str(b),ticksA=ta,ticksB=tb,exact=exact,approx=repr(approx),floor=f,ceil=c)
    return dict(cases=total,approx_floor_wrong=wrong_floor,approx_ceil_wrong=wrong_ceil,
                first_floor=first_floor,first_ceil=first_ceil)

def refusals():
    m0,_=cases()[0];m1,_=cases()[1]
    cursor=Cursor(m0,True);cursor.query(m0,10)
    rejected={}
    checks={"negative_tick":lambda:cursor.query(m0,-1),"reverse_tick":lambda:cursor.query(m0,9),
      "beyond_horizon":lambda:cursor.query(m0,m0.horizon+1),"changed_map":lambda:cursor.query(m1,20),
      "same_version_different_content":lambda:cursor.query(TempoMap(m0.version,m1.rate,m1.ppq,m1.horizon,m1.changes),20),
      "zero_bpm":lambda:build(TempoMap("bad",48000,960,10,((0,Fraction(0)),))),
      "unsorted":lambda:build(TempoMap("bad",48000,960,10,((0,Fraction(120)),(5,Fraction(123)),(4,Fraction(137))))),
      "duplicate_boundary":lambda:build(TempoMap("bad",48000,960,10,((0,Fraction(120)),(0,Fraction(123))))),
      "invalid_ppq":lambda:build(TempoMap("bad",48000,0,10,((0,Fraction(120)),))),
      "bool_tick":lambda:cursor.query(m0,True),
      "bool_rate":lambda:TempoMap("bad",True,960,10,((0,Fraction(120)),)),
      "bool_tempo_boundary":lambda:TempoMap("bad",48000,960,10,((False,Fraction(120)),)),
      "mutable_graph":lambda:TempoMap("mutable",44100,960,100,[(0,Fraction(120))]),
      "mutable_change_entry":lambda:TempoMap("mutable",44100,960,100,([0,Fraction(120)],)),
      "float_bpm":lambda:TempoMap("bad",48000,960,10,((0,120.0),)),
      "malformed_raw_tuple":lambda:Cursor(tuple.__new__(TempoMap,("bad",48000,960,10,[(0,120,1)])),True),
      "whole_overflow":lambda:Cursor((m:=TempoMap("huge",96000,1,MAX,((0,Fraction(1)),))),True).query(m,MAX)}
    for name,fn in checks.items():
        try: fn()
        except (ValueError,OverflowError) as e:rejected[name]=str(e)
        else: raise AssertionError(f"accepted invalid case {name}")
    # Independent review refutations: no externally supplied plan and no
    # shallow mutable tempo-map graph. Copy primitive Fraction components.
    try:Cursor(m0,build(m1),True)
    except TypeError:rejected["unbound_plan_constructor"]="old three-argument constructor unavailable"
    else:raise AssertionError("external plan splice accepted")
    locked=Cursor(m0,True)
    assert locked.query(m0,1000)==(22165,22166)
    for attr,obj in [("segs",build(m1)),("_authority",(m0,build(m1)))]:
        try:setattr(locked,attr,obj)
        except AttributeError:rejected["plan_assignment_"+attr]="owned plan cannot be reassigned"
        else:raise AssertionError("plan reassignment accepted")
    try:del locked._authority
    except AttributeError:rejected["plan_deletion"]="owned plan cannot be deleted and rebound"
    else:raise AssertionError("plan deletion accepted")
    public_stats=locked.stat;public_stats["advances"]=999
    assert locked.stat["advances"]!=999
    # Former list graph is rejected; detached Fraction private mutation and
    # detached read-only view cannot change the committed map snapshot.
    original=Fraction(120)
    snap=TempoMap("copied",44100,960,100,((0,original),))
    old_cursor=Cursor(snap,True)
    assert old_cursor.query(snap,0)==(0,0)
    original._numerator=60
    detached=snap.changes[0][1]
    detached._numerator=30
    assert snap.records==((0,120,1),)
    assert old_cursor.query(snap,100)==(2296,2297)
    edited=TempoMap("copied",44100,960,100,((0,original),))
    assert Cursor(edited,True).query(edited,100)==(4593,4594)
    try:old_cursor.query(edited,100)
    except ValueError:rejected["detached_fraction_edit"]="prior snapshot immutable; explicit new map rejected by old cursor"
    else:raise AssertionError("edited snapshot accepted")
    # Failures must not partially advance a live cursor on a rejected event.
    huge=TempoMap("overflow-after-change",96000,1,MAX,((0,Fraction(120)),(10,Fraction(1))))
    hc=Cursor(huge,True)
    assert hc.query(huge,1)==(48000,48000)
    try:hc.query(huge,MAX)
    except OverflowError:pass
    else:raise AssertionError("accepted overflowing observer")
    assert hc.j==0 and hc.tick==1 and hc.query(huge,2)==(96000,96000)
    rejected["overflow_no_partial_cursor_advance"]="verified successful query stays valid after later overflow"
    # Rebuilding after explicit map replacement yields changed exact output.
    t=1000;c0=Cursor(m0,True).query(m0,t);c1=Cursor(m1,True).query(m1,t)
    assert c0!=c1
    return dict(rejected=rejected,edited_map_refresh=dict(tick=t,old=c0,new=c1))

def write_dataset(path,m,kind):
    segs=build(m);events=ticks_for(m,kind)
    with path.open('x') as f:
        f.write(f"{m.rate} {m.ppq} {m.horizon} {len(m.changes)} {len(events)}\n")
        for t,b in m.changes:f.write(f"{t} {b.numerator} {b.denominator}\n")
        for eid,t in events:f.write(f"{eid} {t}\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",type=Path)
    p.add_argument("--case",choices=[m.version for m,_ in cases()])
    a=p.parse_args()
    if a.dataset:
        m,kind=next((m,k) for m,k in cases() if m.version==a.case)
        write_dataset(a.dataset,m,kind)
    else:
        print(json.dumps(dict(scope="source-only independent exact model; no native/time",
            cases={m.version:evaluate(m,k) for m,k in cases()},
            adversarial_integral_boundaries=boundary_model(),refusals=refusals()),indent=2))
