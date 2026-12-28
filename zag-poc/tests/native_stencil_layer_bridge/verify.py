#!/usr/bin/env python3
"""Read-only archived inputs; separate synthetic layer admission falsifiers."""
import argparse
import csv
import hashlib
import io
import json
import statistics
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from policy import Artifact, Cost, Pair, Policy, Scenario

EXPECTED={
 "hand_results":"d2565be2c065d31dd9ac26fa17d65256b3b700e3a101d340fe315db5b2637253",
 "hand_verification":"13852f012b33e8cd6bc11dacc817ab4ef87fef6ec8dd7f61a802841ace467900",
 "hand_build":"4dccd4d7bbcd31baffccea8e819e0162b7cfd94177c5a934440818712a550d0a",
 "hand_csv":"29d14d2a78338271d91f10fba9970112b60c6490881f32fb05b71063304561b1",
 "generated_verification":"2d4597540cdb39a677b487b385d49c45ba44cc86d17ccf284ffb2d987c9b2bd5",
}
NAMES=("large-center","large-near-edge","weak-9","tiny-4","no-benefit-3","boundary-point",
       "zero-steps","full-grid","multiple-points")


def require(ok,why):
    if not ok: raise RuntimeError(why)


def read(pin,path,raw=False):
    contents=path.read_bytes()
    require(hashlib.sha256(contents).hexdigest()==EXPECTED[pin],f"changed archive: {pin}")
    return contents if raw else json.loads(contents)


def observed(hand, generated):
    timer=read("hand_results",hand/"results.json")
    check=read("hand_verification",hand/"verification.json")
    build=read("hand_build",hand/"build-provenance.json")
    raw=read("hand_csv",hand/"paired.csv",True)
    proof=read("generated_verification",generated/"verification.json")
    require(timer["verification_sha256"]==EXPECTED["hand_verification"] and
            timer["raw_csv_sha256"]==EXPECTED["hand_csv"] and
            timer["images"]==check["images"] and
            build["sylor"]["sha256"]==check["images"]["sylor"] and
            build["head"]==proof["pin"] and proof["timing"] is False,"crosslinked provenance")
    cohort=EXPECTED["hand_csv"]
    h0=Artifact(build["generated_sylor_source_sha256"],check["images"]["sylor"],"hand/argv-base",EXPECTED["hand_build"])
    h1=replace(h0,role="hand/argv-cone")
    def gen_build(mode):
        built=proof["builds"]["cross-"+mode]
        return Artifact(built["source_sha256"],built["elf_sha256"],"generated/"+mode,EXPECTED["generated_verification"])
    g0,g1=gen_build("stock"),gen_build("plan")
    require(len({h0,h1,g0,g1})==4 and h0.elf==h1.elf and len({h0.elf,g0.elf,g1.elf})==3,
            "artifact identity collapsed")
    hardware=f'{timer["cpu_model"]}:cpu{timer["cpu"]}; {timer["scope"]}'
    cases=list(csv.DictReader(io.StringIO(raw.decode())))
    require(len(cases)==timer["num_checked_processes"]==144, "CSV count mismatch")
    lookup=timer["opaque_order_key"]
    seen=set()
    groups={}
    for row in cases:
        case,block,slot=row["case"],row["block"],row["opaque_slot"]
        key=(case,block,slot)
        require(key not in seen and int(row["wall_ns"])>0,"invalid paired evidence")
        seen.add(key)
        groups.setdefault(case,{}).setdefault(block,{})[lookup[slot]]=int(row["wall_ns"])
    require(set(groups)==set(NAMES[:2])==set(timer["stats"]),"scope changed")
    rows=[]
    hp=[]
    gp=[]
    protected={}
    hold_names={"no-benefit-3":"no-work-saved-2","boundary-point":"edge-output","zero-steps":"zero-steps",
                "full-grid":"full-output","multiple-points":"two-output"}
    gen_index={"large-center":"12","large-near-edge":"11","weak-9":"10",
               "no-benefit-3":"6","boundary-point":"13","zero-steps":"7"}
    for name in NAMES:
        hand_key="vary-4-1" if name=="tiny-4" else name
        h=check["holds"][hold_names[name]] if name in hold_names else check["exact"][hand_key]
        gi=gen_index.get(name)
        g=proof["examples"].get(gi) if gi else None
        hr="timed" if name in groups else ("direct_cone_refuses" if name in hold_names else "untimed_correctness")
        gr=("untimed_full_schedule_fallback" if name in ("no-benefit-3","zero-steps","boundary-point")
            else "outside_single_point_interface" if name in ("full-grid","multiple-points")
            else "untimed_correctness" if g else "no_matching_archived_fixture")
        protected[name]={"hand":{"status":hr,"verified":h},
                         "generated":{"status":gr,"verified":g}}
        hfix=f'{h["input_sha256"]}/{h["n"]}/{h["t"]}/{h.get("query","")}/{h.get("observation","one")}'
        hp.append(Scenario(name,hfix,hardware,"whole_process_wall_candidate_over_reference"))
        # The generated study has no timing protocol and its archive contains
        # case identity/answer, not a SHA of the test bytes. Never infer equality.
        gfix=f'{EXPECTED["generated_verification"]}/case:{gi or "unmatched:"+name}'
        gp.append(Scenario(name,gfix,"no_generated_timing_protocol",
                           "whole_process_wall_candidate_over_reference"))
        if name in groups:
            grouped=groups[name]
            require(len(grouped)==12 and all(len(x)==6 for x in grouped.values()), "incomplete pairs")
            ratios=[x["Sylor-cone"]/x["Sylor-base"] for x in grouped.values()]
            archived=timer["stats"][name]["paired_comparisons"]["Sylor-cone_over_Sylor-base"]["wall"]["paired_ratio"]
            require(archived["pairs"]==12 and abs(statistics.median(ratios)-archived["median"])<1e-14,
                    "paired median differs from archived")
            lo,hi=map(lambda v:Decimal(str(v)),archived["bootstrap90"])
            rows.append(Pair(h1,h0,hp[-1],"archive",cohort,12,lo,hi,True))
            protected[name]["hand"]["archived_paired_median"]=archived["median"]
        if name in NAMES[:2]:
            require(h["output"]!=g["answer"] and h["query"]==[g["x"],g["y"]] and h["n"]==g["n"] and h["t"]==g["steps"],
                    "expected matching geometry but distinct observation bytes")
    hpol=Policy(h0,hp,"archive")
    gres=Policy(g0,gp,"archive")
    hperf=hpol.run("hand-perf","performance",h1,rows)
    gperf=gres.run("generated-perf-with-historical-pairs","performance",g1,rows)
    require(not hperf["accepted"] and not gperf["accepted"] and hpol.incumbent==h0 and gres.incumbent==g0,
            "promoted incomplete archived evidence")
    require(len(hperf["confirmed_rows"])==2 and not gperf["confirmed_rows"],"lost same-image distinctions")
    require([i["reason"] for i in gperf["issues"][:2]]==["not_comparable","not_comparable"],
            "accepted transposed historical timings")
    return {"protected":protected,"hand_artifacts":[h0.__dict__,h1.__dict__],
            "generated_artifacts":[g0.__dict__,g1.__dict__],
            "required_are_explicit_research_holds_not_shipping_criteria":True,
            "hand_decision":hperf,"generated_decision":gperf,
            "generated_timing_count":0,"new_timings":0}


def synthetic():
    # Invented measurements and artifacts; this section is not a stencil result.
    scenario=tuple(Scenario(n,"syntax-only-fake:"+n,"fake-hardware-and-method","fake_ratio")
                   for n in ("center","weak","forced-stock"))
    art=lambda role: Artifact("SYNTHETIC-SOURCE:"+role,"SYNTHETIC-ELF:"+role,role,"synthetic-build")
    stock,fast,cheap,bad,rerun=[art("synthetic-"+x) for x in ("stock","fast","cheap","bad","rerun")]
    p=Policy(stock,scenario,"synthetic")
    def pairs(c,r,values,watch=scenario,domain="synthetic"):
        return [Pair(c,r,s,domain,"synthetic-packet",12,Decimal(str(low)),Decimal(str(high)),True)
                for s,(low,high) in zip(watch,values)]
    stable=(0.97,0.99)  # a bounded no-regression receipt, not exact runtime equality
    win=(0.8,0.9)
    loss=(1.01,1.03)
    uncertain=(0.94,1.02)
    cost=lambda c,r:Cost(c,r,"synthetic","peak_scratch_bytes_all_protected",scenario,"synthetic-cost",1024,900)
    traces={}
    def attempt(name,layer,c,rows,result,bytes_=None):
        d=p.run(name,layer,c,rows,bytes_)
        require(d["accepted"]==result,name)
        traces[name]=d
        return d
    attempt("efficiency-before-lock","efficiency",cheap,pairs(cheap,stock,(win,stable,stable)),False,cost(cheap,stock))
    attempt("performance-lock","performance",fast,pairs(fast,stock,(win,stable,stable)),True)
    # Two synthetic wins and smaller size can't pay for one protected slowdown.
    d=attempt("efficiency-one-regression","efficiency",bad,pairs(bad,fast,(win,loss,win)),False,cost(bad,fast))
    require(any(i.get("scenario")=="weak" and i["reason"]=="regression" for i in d["issues"]),d)
    d=attempt("efficiency-uncertain","efficiency",bad,pairs(bad,fast,(win,uncertain,stable)),False,cost(bad,fast))
    require(any(i["reason"]=="nonregression_not_established" for i in d["issues"]),d)
    d=attempt("efficiency-upper-bound-reaches-floor","efficiency",bad,
              pairs(bad,fast,(stable,(0.98,1),stable)),False,cost(bad,fast))
    require(any(i.get("scenario")=="weak" and i["reason"]=="nonregression_not_established" for i in d["issues"]),d)
    just_above="1.00000000000000000001"
    d=attempt("efficiency-rounding-can-hide-loss","efficiency",bad,
              pairs(bad,fast,(stable,(just_above,just_above),stable)),False,cost(bad,fast))
    require(any(i.get("scenario")=="weak" and i["reason"]=="regression" for i in d["issues"]),d)
    d=attempt("efficiency-wrong-cost-scope","efficiency",bad,pairs(bad,fast,(stable,stable,stable)),False,
              replace(cost(bad,fast),scope=scenario[:2]))
    require(any(i["reason"]=="no_comparable_efficiency_improvement" for i in d["issues"]),d)
    g=(*scenario[:2],replace(scenario[2],environment="wrong measurement scope"))
    d=attempt("efficiency-wrong-scope","efficiency",bad,pairs(bad,fast,(stable,stable,stable),watch=g),False,cost(bad,fast))
    require(any(i.get("scenario")=="forced-stock" and i["reason"]=="not_comparable" for i in d["issues"]),d)
    mismetric=(*scenario[:2],replace(scenario[2],metric="fake_per_request_ratio"))
    d=attempt("efficiency-wrong-normalization","efficiency",bad,
              pairs(bad,fast,(stable,stable,stable),watch=mismetric),False,cost(bad,fast))
    require(any(i.get("scenario")=="forced-stock" and i["reason"]=="not_comparable" for i in d["issues"]),d)
    d=attempt("efficiency-wrong-domain","efficiency",bad,pairs(bad,fast,(stable,stable,stable),domain="archive"),False,cost(bad,fast))
    require(all(i["reason"]=="not_comparable" for i in d["issues"]),d)
    changed=list(pairs(bad,fast,(stable,stable,stable)));changed[1]=replace(changed[1],same_output=False)
    d=attempt("efficiency-different-output","efficiency",bad,changed,False,cost(bad,fast))
    require(any(i["reason"]=="different_output" for i in d["issues"]),d)
    d=attempt("efficiency-duplicate-receipt","efficiency",bad,changed+changed[:1],False,cost(bad,fast))
    require(any(i["reason"]=="duplicate_pair" for i in d["issues"]),d)
    attempt("efficiency-valid","efficiency",cheap,pairs(cheap,fast,(stable,stable,stable)),True,cost(cheap,fast))
    # Fresh performance rerun cannot drop the old lock, even while faster than
    # the current efficiency incumbent in the subset directly compared.
    d=attempt("rerun-missing-lock-comparison","performance",rerun,pairs(rerun,cheap,(win,stable,stable)),False)
    require(p.incumbent==cheap and p.performance_anchors==(fast,),d)
    attempt("rerun-valid","performance",rerun,pairs(rerun,cheap,(win,stable,stable))+pairs(rerun,fast,(win,stable,stable)),True)
    d=attempt("efficiency-after-rerun-cannot-drop-original-lock","efficiency",bad,
              pairs(bad,rerun,(stable,stable,stable))+pairs(bad,fast,(stable,loss,stable)),False,cost(bad,rerun))
    require(p.incumbent==rerun and p.performance_anchors==(fast,rerun),d)
    try:
        p.run("rerun-valid","performance",rerun,[])
    except ValueError:
        pass
    else:
        raise RuntimeError("reused attempt ID")
    # Receipt shape and compound-key falsifiers are separate from the
    # performance/efficiency attempt chain above.
    schema=Policy(stock,scenario,"synthetic")
    correct=pairs(fast,stock,(win,win,win))
    malformed_counts={}
    for label,n in (("nan",float("nan")),("boolean",True),("float_12",12.0)):
        wrong=[replace(correct[0],n=n),*correct[1:]]
        decision=schema.run("noninteger-count-"+label,"performance",fast,wrong)
        require(not decision["accepted"] and any(i.get("scenario")=="center" and
                i["reason"]=="insufficient_pair" for i in decision["issues"]),decision)
        malformed_counts[label]=decision
    wall=replace(scenario[0],name="shared-label",metric="synthetic_wall_per_process")
    cpu=replace(wall,metric="synthetic_cpu_per_process")
    multi=Policy(stock,(wall,cpu),"synthetic")
    both=pairs(fast,stock,(win,win),watch=(wall,cpu))
    partial=multi.run("wall-cannot-cover-cpu","performance",fast,both[:1])
    require(not partial["accepted"] and any(i["metric"]==cpu.metric for i in partial["issues"]),partial)
    complete=multi.run("matched-distinct-metrics","performance",fast,both)
    require(complete["accepted"] and {r["metric"] for r in complete["confirmed_rows"]}=={wall.metric,cpu.metric},complete)
    try:
        Policy(stock,(wall,replace(wall,fixture="another-fixture")),"synthetic")
    except ValueError:
        pass
    else:
        raise RuntimeError("same scenario+metric entered twice")
    return {"warning":"synthetic numbers only; entirely separate evidence domain","checks":traces,
            "duplicate_attempt_id_rejected":True,"bad_sample_count_types":malformed_counts,
            "compound_key":{"wall_only":partial,"wall_and_cpu":complete,
                            "identical_key_rejected_even_with_another_fixture":True}}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("hand_archive",type=Path)
    ap.add_argument("generated_archive",type=Path)
    ar=ap.parse_args()
    print(json.dumps({"archive_pins":EXPECTED,"archive_only":observed(ar.hand_archive,ar.generated_archive),
                      "synthetic_only":synthetic()},sort_keys=True,indent=2))


if __name__=="__main__": main()
