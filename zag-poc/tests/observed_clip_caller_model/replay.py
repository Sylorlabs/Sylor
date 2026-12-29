#!/usr/bin/env python3
from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random
import subprocess
from model import Model,Scroll,PIN,PINS,bind_sources,require,sha

def hit(m,rect,i,label=b"L"):
    m.hit(*rect,i,2,3,4,5,1000+i,label)


def miss(v):
    m=Model(origin=7,scale=2,surface=(240,150),variant=v)
    m.do_apply()
    m.narrow(120,0,10,90)
    m.draw(0,0,240,150,17,"miss-content")
    return m


def thresholds(v):
    m=Model(cap=3,variant=v)
    m.narrow(0,0,44,100)
    hit(m,(0,0,100,100),1,b"a\0\xff")     # exactly 44: yes
    m.narrow(0,0,43,100)
    hit(m,(0,0,100,100),2,b"drop")         # normal and below 44: drop
    hit(m,(700,5,43,100),3,b"audit")       # nominally small and disjoint: full original record
    hit(m,(700,6,100,43),4,b"audit")       # third record fills capacity
    hit(m,(0,0,100,100),5,b"full-but-drop") # geometry drop still counts
    hit(m,(0,0,43,100),6,b"full-audit")    # room failure, no geometry drop
    m.origin=12
    hit(m,(0,0,100,100),7,b"offscreen-origin")
    m.origin=0;m.rec=0
    hit(m,(0,0,100,100),8,b"recording-disabled")
    m.audit_x(-0.01,100.01,"within-tolerance")
    m.audit_x(-0.02,100.02,"actual-overflow") # one count if both ends outside
    m.origin=1;m.audit_x(-9.0,999.0,"origin-no-audit")
    m.origin=0;m.audit=0;m.audit_x(-9.0,999.0,"disabled-audit")
    return m


def scroll(v):
    m=Model(origin=7,scale=2,variant=v);m.do_apply();saved=m.save()
    m.origin=20
    s=Scroll(81,off8=-26,pinned=1,mode=0)
    require(m.begin(s,20,30,50,55,10)==33,"signed rounding of cursor")
    require(m.visibility(-92,2)==0 and m.visibility(-91,2)==1,"half-open virtualization window")
    m.draw(60,60,140,110,19,"content")
    m.end(s,saved,200,(14,2,210,12,37,"chrome-marker"))
    return m


def projection_keys(v):
    m=Model(logical=(1,1,80,80),origin=2,scale=1,surface=(96,96),variant=v)
    m.do_apply();m.raw_surface_override((54,54,54,54));m.do_apply() # same fact, device stores needed
    m.origin=7;m.do_apply()                                        # origin participates
    m.scale=2;m.do_apply()                                         # scale participates
    # Model an independently supplied new surface of a different extent;
    # this is a cache-key falsifier, not a production resize replay.
    m.width=m.height=81
    m.pixels=bytearray(m.width*m.height)
    m.do_apply()                                                  # surface extent participates
    m.draw(0,0,81,81,55,"after-surface-change")
    return m


def repeat(v):
    m=Model(scale=1,cap=24,surface=(112,105),variant=v)
    m.do_apply();saved=m.save()
    for i in range(32):
        s=Scroll(71,off8=8,pinned=1)
        m.begin(s,22,16,70,72,4)
        hit(m,(26,20,64,64),i,b"Repeated content")
        m.draw(16,18,86,65,19,"repeated-content")
        m.end(s,saved,110,(4,72,65,15,26,"repeated-chrome"))
    return m


def expected_checks(name,m):
    if name=="miss-write":
        require(m.logical==(120,0,120,90) and m.device==(254,0,254,150),"wrong anchored empty miss state")
        require(m.logs[-2][3]==(254,0,254,180),"wrong raw apply origin/scale")
        require(not any(m.pixels),"empty raster affected a pixel")
    elif name=="hit-and-audit":
        require([r[:5] for r in m.hits]==[(0,0,44,100,1),(700,5,43,100,3),(700,6,100,43,4)],"43/44 or audit shape differs")
        require(m.hits[0][10:]==("6100ff",3,0,0) and m.hits[0][9]==1001,"label/link state")
        require(m.hdrop==2 and m.ov==1 and all(r[4] not in (2,5,6,7,8) for r in m.hits),"drop/cap/record/origin order")
    elif name=="scroll-restore":
        require(m.scroll_registry==[(20,30,50,55,81)],"bleed leaked into viewport")
        require(("scroll-state",200,145,26,1160) in m.logs,"pull computed after repinning")
        draw_content=m.pixels[60*m.width+60]
        require(m.device==(14,0,214,150) and m.origin==20 and draw_content==19,"restoration or bleed mask")
        require(m.pixels[2*m.width+14]==37 and m.pixels[2*m.width+13]==0,"chrome did not observe restored clip")
        require(m.logs[-1][0:4]==("draw","chrome-marker",0,20),"chrome before v_on cleared / restore")
        require((0,-100000,100000,2,1,1)==m.v,"virtualization flags/counters")
    elif name=="projection-key/override":
        require(m.logs[2]==m.logs[0],"cached replay failed to overwrite independently changed device clip")
        require(m.logs[3][4]==(8,1,87,80),"origin change not visible")
        require(m.logs[4][4]==(16,2,96,96),"scale not visible")
        require(m.device==(16,2,81,81) and sum(v!=0 for v in m.pixels)==65*79,"surface size not visible")
    elif name=="repeated-frame":
        require(len(m.hits)==24 and [r[4] for r in m.hits]==list(range(24)),"hit records not replayed")
        require(len(m.scroll_registry)==16 and m.hdrop==0,"registry or drop side-effect changed")
        require(m.cost["apply_calls"]==65 and m.cost["surface_store_words"]==260,"apply stores skipped")


def random_scenario(v,i):
    r=Random(68917+i);sc=r.randint(1,3)
    m=Model(logical=(0,0,60,60),origin=r.randint(-9,9),scale=sc,surface=(119,107),variant=v,
            cap=r.randrange(0,6),rec=r.randrange(2),audit=r.randrange(2),logical_width=60)
    m.do_apply();saved=m.save()
    for j in range(8):
        m.origin=r.randint(-9,9)
        if j%3==0:
            s=Scroll(i*100+j,off8=r.randint(-35,80),pinned=r.randrange(2),mode=r.randrange(3))
            m.begin(s,r.randint(-9,29),r.randint(-9,29),r.choice((27,43,44,88)),r.choice((27,43,44,88)),r.randrange(9))
            hit(m,(r.randint(-6,66),r.randint(-6,66),r.choice((43,44,45,92)),r.choice((43,44,45,92))),j)
            m.draw(r.randint(-7,85),r.randint(-7,85),r.randrange(31),r.randrange(31),33,"fuzz-before")
            m.end(s,saved,r.randint(0,180),(0,0,22,37,48,"fuzz-chrome"))
        elif j%3==1:
            m.narrow(r.randint(-9,70),r.randint(-9,70),r.randint(-2,100),r.randint(-2,100))
            hit(m,(r.randint(-6,66),r.randint(-6,66),43,90),j)
        else:
            m.restore(saved)
            m.audit_x(-0.02,62.0,"fuzz-audit")
    return m


def main():
    p=ArgumentParser();p.add_argument("kintsura",type=Path);a=p.parse_args()
    root=a.kintsura.resolve()
    require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()==PIN,"wrong Kintsura pin")
    bind_sources(root)
    scenarios={"miss-write":miss,"hit-and-audit":thresholds,"scroll-restore":scroll,
               "projection-key/override":projection_keys,"repeated-frame":repeat}
    cases={}
    for name,fn in scenarios.items():
        s,b=fn("stock"),fn("memo")
        expected_checks(name,s);expected_checks(name,b)
        same=s.snapshot()
        require(same==b.snapshot(),name+" projection memo changed observer")
        cases[name]={"observer_sha256":sha(json.dumps(same,separators=(",",":"),sort_keys=True).encode()),
                     "logical":s.logical,"device":s.device,"origin":s.origin,"hdrop":s.hdrop,"hit_count":len(s.hits),
                     "hit_ids":[h[4] for h in s.hits],"audit_overflow_count":s.ov,"painted_pixels":same["painted"],
                     "stock":s.cost,"memo":b.cost}
    bad={}
    for mutant,name in [("miss_no_write","miss-write"),("capacity_first","hit-and-audit"),
                        ("always_clip_undersized","hit-and-audit"),("reject_equal_44","hit-and-audit"),
                        ("hit_leaks_origin","hit-and-audit"),("restore_applies_current_origin","scroll-restore"),
                        ("restore_leaks_origin","scroll-restore"),("chrome_before_restore","scroll-restore"),
                        ("bleed_widens_viewport","scroll-restore"),("cache_missing_origin","projection-key/override"),
                        ("cache_missing_surface","projection-key/override"),("memo_skips_stores","projection-key/override")]:
        fn=scenarios[name]
        ok,changed=fn("stock").snapshot(),fn(mutant).snapshot()
        delta=sorted(k for k in ok if ok[k]!=changed[k]);require(delta,mutant+" escaped")
        bad[mutant]={"case":name,"changed_observers":delta}
    total=0
    for i in range(160):
        s,b=random_scenario("stock",i),random_scenario("memo",i)
        require(s.snapshot()==b.snapshot(),("random observer differs",i))
        total+=s.cost["pure_projections"]-b.cost["pure_projections"]
    overflow=Model(logical=(0,0,(1<<31)-1,20),origin=1,scale=2,variant="memo")
    try:overflow.do_apply()
    except ValueError as e: outside=str(e)
    else:raise RuntimeError("overflow must not be admitted")
    print(json.dumps({"pin":PIN,"providers_sha256":PINS,"scope":"source-derived model only; no Kintsura executable or timing",
                      "hand_witnesses":cases,"mutants_falsified":bad,"random_state_sequences":160,
                      "random_pure_projections_saved":total,"overflow_scope_refusal":outside},
                     sort_keys=True,indent=2))


if __name__=="__main__":main()
