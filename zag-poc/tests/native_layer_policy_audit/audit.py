#!/usr/bin/env python3
"""Independent archive and synthetic policy-falsifier replay (no native runs)."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

PINS = {
    "tests/lsp_direct_completion/focused-pairs.csv": "348e6e7e6cd87bc032a0ac00aa7114d89cdec6d60fa2a46c26ac4f2af7c1836e",
    "tests/lsp_direct_completion/stock-pairs.csv": "1d0709e3cb4f18bbbb276195617f368f8eef0602c1a9d2ea0e5afd6bebd7fafe",
    "tests/lsp_direct_completion/cpp-paired.csv": "2d7c928e5f0d1d02aa1769b1b44f3fd5c207aba68bc0543fd755d13de73456b8",
    "tests/field_type_view/results/clean-blocks.csv": "ef90e379e4bb71eed07167c3d97950d5210b5ffe53e1ea791797528deb347823",
    "tests/inflate_window_probe/paired.csv": "45853da1fb4dccaf2cb4d6e7bbe14691076d9ae966426321e9d8b689712d1aeb",
}


def rd(x):
    return round(float(x), 9)


def archive(repo):
    def rows(path):
        data=(repo/path).read_bytes()
        assert hashlib.sha256(data).hexdigest()==PINS[path], path
        return list(csv.DictReader(data.decode("ascii").splitlines()))

    def lsp(label):
        rs=[r for r in rows(f"tests/lsp_direct_completion/{label}-pairs.csv") if r["case"]=="actual-isa"]
        a=[int(r["base_ns"]) for r in rs]
        b=[int(r["candidate_ns"]) for r in rs]
        p=statistics.median(Fraction(y,x) for x,y in zip(a,b,strict=True))
        return dict(pairs=len(a),candidate_over_reference_paired=rd(p),
                    separate_marginal_ratio=rd(Fraction(statistics.median(b),statistics.median(a))),
                    candidate_wins=sum(y<x for x,y in zip(a,b,strict=True)))

    f=lsp("focused"); s=lsp("stock")
    assert f["candidate_over_reference_paired"]<1<s["candidate_over_reference_paired"]
    assert s["separate_marginal_ratio"]<1
    cpp=[r for r in rows("tests/lsp_direct_completion/cpp-paired.csv") if r["fixture"]=="actual-isa"]
    cpp_counts=sorted({int(r["requests_per_arm"]) for r in cpp})
    assert cpp_counts==[248]

    g=defaultdict(dict)
    for r in rows("tests/field_type_view/results/clean-blocks.csv"):
        b=g[r["case"],r["pair"]]
        assert r["mode"] not in b
        b[r["mode"]]=r
    def field(c):
        bs=[d for (case,_),d in g.items() if case==c]
        assert len(bs)==6 and all(set(d)=={"base","view"} for d in bs)
        def vals(m,k):
            return [int(d[m][k]) for d in bs]
        def ratio(k):
            return rd(statistics.median(Fraction(y,x) for x,y in zip(vals("base",k),vals("view",k),strict=True)))
        k="peak_rss_kib"
        return dict(pairs=len(bs),wall=ratio("wall_ns"),cpu=ratio("total_cpu_ns"),
                    rss_base_median=int(statistics.median(vals("base",k))),
                    rss_view_median=int(statistics.median(vals("view",k))),
                    rss_savings_in_every_pair=all(b<a for a,b in zip(vals("base",k),vals("view",k),strict=True)))
    fp,fe=field("parser"),field("encoder")
    assert fp["rss_savings_in_every_pair"] and fp["wall"]>1 and fp["cpu"]>1
    assert fe["wall"]<1

    iz=defaultdict(dict)
    for r in rows("tests/inflate_window_probe/paired.csv"):
        b=iz[r["fixture"],r["block"]]
        assert r["mode"] not in b
        b[r["mode"]]=r
    scores={}; baseline_total=selected_total=0
    for case in sorted({i[0] for i in iz}):
        rs=[d for (c,_),d in iz.items() if c==case]
        assert len(rs)==6 and all(len({v["output_sha256"] for v in d.values()})==1 for d in rs)
        a=[int(d["base"]["wall_ns"]) for d in rs]
        b=[int(d["window"]["wall_ns"]) for d in rs]
        scores[case]=rd(statistics.median(Fraction(y,x) for x,y in zip(a,b,strict=True)))
        baseline_total+=statistics.median(a); selected_total+=statistics.median(b)
    assert selected_total<baseline_total and any(x>1 for x in scores.values())
    return dict(isa_focused=f,isa_stock=s,isa_gcc_internal_requests=cpp_counts,
                field_parser=fp,field_encoder=fe,
                field_archive_report_wall_upper={"parser":1.0110,"encoder":1.0224},
                inflater_per_fixture_candidate_over_reference=scores,
                inflater_illegal_aggregate_ratio=rd(selected_total/baseline_total))


def synthetic():
    """Small independent reference gate; inputs are counterfactual, not receipts."""
    key=("fixture:sha256","build-env:v1","launch:v1","x86-linux-CPU7",
         "whole-process","wall","ns","candidate/reference","lower","p50")
    key_cpu=(*key[:5],"total-cpu",*key[6:])
    storage=("fixture:sha256","build-env:v1","launch:v1","x86-linux-CPU7",
             "exact-artifact","ELF-size","bytes","candidate/reference","lower","exact")
    def accepted(row, expected, incumbent, challenger, exact_equality=False):
        if row["key"]!=expected or row["from"]!=incumbent or row["to"]!=challenger:
            return False
        if row.get("equivalent") is not True or row.get("positive_receipt") is not True:
            return False
        try:
            upper=Decimal(row["upper"])
        except (InvalidOperation,KeyError,TypeError):
            return False
        return upper.is_finite() and upper>0 and (upper<1 or exact_equality and upper==1)
    def row(k=key,a="p80",b="e79",upper="0.995",**extra):
        return {"key":k,"from":a,"to":b,"upper":upper,
                "equivalent":True,"positive_receipt":True,**extra}

    good=row()
    checks={}
    def reject(label,r,expect=key):
        assert not accepted(r,expect,"p80","e79")
        checks[label]="keep-incumbent"
    def edit(**d):
        return {**good,**d}
    def change(i,v):
        k=list(key);k[i]=v
        return edit(key=tuple(k))
    assert accepted(good,key,"p80","e79")
    checks["direct_proven_nonregression"]="admit-only-if-all-other-locks"
    reject("old_reference_A100_candidate_E90_does_not_preserve_B80",row(a="a100",upper="0.90"))
    reject("new_ELF_same_role_name",row(b="e79-rebuilt"))
    reject("different_fixture_bytes_same_label",change(0,"fixture:changed"))
    reject("different_build_route",change(1,"build-env:focused"))
    reject("different_launch_alternate_cwd",change(2,"launch:alternate-cwd"))
    reject("different_CPU",change(3,"x86-linux-CPU3"))
    reject("same_unit_but_per_request",change(4,"per-request"))
    reject("same_scope_but_output_throughput",change(5,"throughput"))
    reject("unit_not_declared",change(6,"ms"))
    reject("inverted_ratio",change(7,"reference/candidate"))
    reject("higher_vs_lower",change(8,"higher"))
    reject("tail_is_not_p50",change(9,"p95"))
    reject("truthy_not_positive_semantics",edit(equivalent="passed"))
    reject("numeric_not_positive_semantics",edit(equivalent=1))
    reject("no_positive_receipt",edit(positive_receipt=False))
    reject("missing_upper", {k:v for k,v in good.items() if k!="upper"})
    reject("nan_upper",edit(upper="NaN"))
    reject("zero_upper",edit(upper="0"))
    reject("unknown_grade_exact_boundary",edit(upper="1.0"))
    reject("float_rounds_false_tie",edit(upper="1.00000000000000000001"))
    assert float("1.00000000000000000001")==1.0
    # Independently require all locks, unique rows, and strict cost benefit.
    def efficiency(rows):
        by={}
        for r in rows:
            if r["key"] in by: return False
            by[r["key"]]=r
        if set(by)!={key,key_cpu,storage}: return False
        return all(accepted(by[k],k,"p80","e79") for k in (key,key_cpu,storage))
    cpu_good=row(k=key_cpu); cpu_bad=row(k=key_cpu,upper="1.002")
    smaller=row(k=storage,upper="0.82")
    assert efficiency([good,cpu_good,smaller])
    assert not efficiency([good,cpu_bad,smaller])
    assert not efficiency([good,smaller])
    assert not efficiency([good,cpu_good,smaller,cpu_bad])
    assert not efficiency([good,cpu_good,row(k=storage,upper="1")])
    for k in ("one_metric_regressed_despite_smaller_object","required_metric_missing",
              "duplicate_good_and_bad_same_key","cost_not_strictly_improved"):
        checks[k]="keep-incumbent"

    # Mirrors only historical mean/noise/sign logic, not a proposed gate.
    ref=[1000]*30; repeat=[1030]*30
    allowance=max(abs(x-y) for x,y in zip(ref,repeat,strict=True))*len(ref)
    assert sum([1020]*30)<=sum(ref)+allowance
    assert not any(1020-x>30 for x in ref)
    assert Fraction(1,2**30)<Fraction(1,200) # the other 30 wins pass 99%-family=2
    assert Fraction(1020,1000)>1 and Fraction(90,80)>1
    return {"outcomes":checks,"historical_additive_noise_allows_actual_slowdown_pct":2,
            "against_old_baseline_misses_incumbent_slowdown_pct":12.5,
            "small_all_wins_6_pair_sign_tail":str(Fraction(1,2**6))}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("research_zag_poc",type=Path)
    args=p.parse_args()
    print(json.dumps({"native_runs":0,"archives":archive(args.research_zag_poc),
                      "synthetic_contract_falsifiers":synthetic()},sort_keys=True,indent=2))


if __name__=="__main__":
    main()
