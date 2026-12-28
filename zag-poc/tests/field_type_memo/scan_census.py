#!/usr/bin/env python3
"""Exact boxed-shadow field-prefix counts; explicitly not timing or implementation."""
from __future__ import annotations
import argparse, collections, csv, gzip, json, sys

# The pinned source and per-query boxed winner confirm one AInstr identity in
# each ARM testcase. The boxed CSV has printable names, not pointer identities:
# do not infer shared identity from a printed name in an arbitrary new workload.
A_INSTR = ("kind", "dst", "src", "imm", "disp", "lbl")
ARM_LOGS = {"arm-smoke", "arm-encoder-contract", "arm-optimizer"}

def read(path):
    op = gzip.open if path.endswith(".gz") else open
    by = collections.defaultdict(list)
    with op(path, "rt", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            label = r["log"].removesuffix(".shadow.stderr")
            for k in ("fact_id", "formal_zero_idx", "field_zero_idx", "visits",
                      "exact_agree", "refused"):
                r[k] = int(r[k])
            assert r["field_zero_idx"] >= 0
            assert r["visits"] == r["exact_agree"] + r["refused"], r
            by[label].append(r)
    return by

def counters(trace_log):
    # The verified summary supplies zero-offer workloads absent from the CSV.
    result = {}
    if trace_log:
        with open(trace_log, encoding="utf-8") as f:
            for line in f:
                if " legacy ordinary total " not in line:
                    continue
                parts = line.split()
                case = parts[0].removesuffix(".shadow.stderr")
                result[case] = dict(
                    positive_queries=int(line.split(" positive uses ")[1].split()[0]),
                    unmatched_queries=int(line.split(" unmatched legacy ")[1].split()[0]),
                    ordinary_queries=int(line.split(" legacy ordinary total ")[1].split()[0]),
                )
    return result

def summarize(rows, totals, label):
    ids = {r["fact_id"] for r in rows}
    assert ids == set(range(len(rows))), label
    yes = [r for r in rows if r["exact_agree"] > 0]
    q = sum(r["exact_agree"] for r in yes)
    known_prefix = sum(r["exact_agree"] * (r["field_zero_idx"] + 1) for r in yes)
    once_per_site = sum(r["field_zero_idx"] + 1 for r in yes)
    info = dict(
        matched_queries=q,
        positive_sites=len(yes),
        repeat_queries=q - len(yes),
        legacy_field_member_comparisons=known_prefix,
        native_site_memo_first_hit_member_comparisons=once_per_site,
        native_site_memo_repeat_comparisons_avoidable=known_prefix - once_per_site,
        native_local_base_type_calls_syntactically_present=2*q,
        native_local_base_type_calls_removable_by_reuse=q,
        legacy_struct_lookup_calls=q,
        # Two literal make(1) calls initialize a dummy StructDecl on this path;
        # this is source-level call count, not measured malloc/syscall traffic.
        legacy_struct_dummy_make_calls_in_source=2*q,
    )
    if totals:
        assert totals["positive_queries"] == q, label
        info |= {k:v for k,v in totals.items() if k != "positive_queries"}
        assert totals["ordinary_queries"] == sum(r["visits"] for r in rows) + totals["unmatched_queries"], label
        info["diagnostic_flat_sidecar_pointer_comparisons"] = (
            sum(r["visits"] * (r["fact_id"] + 1) for r in rows)
            + totals["unmatched_queries"] * len(rows)
        )
        info["legacy_struct_dummy_make_calls_all_ordinary_in_source"] = 2 * totals["ordinary_queries"]
    if label in ARM_LOGS:
        assert yes and all(r["struct"]=="AInstr" and A_INSTR[r["field_zero_idx"]]==r["field"]
                           for r in yes), label
        owner_formal = {(r["owner"],r["formal_zero_idx"],r["formal"]) for r in yes}
        owner_field = {(r["owner"],r["formal_zero_idx"],r["field_zero_idx"]) for r in yes}
        used = {r["field_zero_idx"] for r in yes}
        info |= dict(
            proven_nominal_decls=1,
            positive_owner_formals=len(owner_formal),
            positive_owner_formal_fields=len(owner_field),
            distinct_schema_fields_observed=len(used),
            lazy_schema_first_hit_member_comparisons=sum(i+1 for i in used),
            eager_schema_definition_rows_visited=len(A_INSTR),
        )
    return info

def fixture(n, mode, shape):
    assert 0 <= n <= 4096
    assert mode in ("value", "pointer", "scalar")
    assert shape in ("statement", "arithmetic")
    xdecl = {"value":"Six", "pointer":"*Six", "scalar":"i64"}[mode]
    xarg = {"value":"row", "pointer":"&row", "scalar":"4294967297"}[mode]
    term = "p" if mode=="scalar" else "p.f"
    # Different syntactic contexts exercise different compiler query multiplicity.
    # Runtime loops would not create distinct source sites.
    s = ["struct Six { a:i32, b:i32, c:i32, d:i32, e:i32, f:i64 }",
         f"fn read(p:{xdecl}) i64 {{", "    let total:i64 = 0;"]
    for i in range(n):
        if shape=="statement":
            s += [f"    let v{i}:i64 = {term};", f"    total = total + v{i};"]
        else:
            s += [f"    total = {term} + total;"]
    s += ["    return total;", "}", "fn main() i32 {"]
    if mode!="scalar":
        s += ["    let row:Six = Six{.a=1,.b=2,.c=3,.d=4,.e=5,.f=4294967297};"]
    s += [f"    if (read({xarg}) == {n*4294967297}) {{ return 42; }}",
          "    return 1;", "}"]
    return "\n".join(s)

p=argparse.ArgumentParser(description=__doc__)
subs=p.add_subparsers(dest="action",required=True)
a=subs.add_parser("census")
a.add_argument("boxed_csv",help="boxed shadow CSV or CSV.gz")
a.add_argument("--verified-log",help="verified summary; includes cases with no CSV rows")
a=subs.add_parser("fixture")
a.add_argument("n",type=int,help="number of distinct same-selector source sites")
a.add_argument("--mode",choices=("value","pointer","scalar"),default="value")
a.add_argument("--shape",choices=("statement","arithmetic"),default="arithmetic")
args=p.parse_args()
if args.action=="census":
    d=read(args.boxed_csv)
    verified=counters(args.verified_log)
    out={k:summarize(d.get(k,[]),verified.get(k),k) for k in sorted(d.keys()|verified.keys())}
    json.dump(out, sys.stdout, indent=2, sort_keys=True); print()
else:
    print(fixture(args.n,args.mode,args.shape))
