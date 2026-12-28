#!/usr/bin/env python3
"""Summarize exact parser oracles, work model, and paired per-process measurements."""
import argparse,csv,json,statistics
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
p.add_argument("work",type=Path)
a=p.parse_args()
root,work=a.root.resolve(),a.work.resolve()
fixture=work/"candidate/fixtures"
sources={
    "parser":root/"selfhost/parse_test.syl",
    "encoder":root/"tests/aarch64_memory_offset_encoder.syl",
    "x86":root/"selfhost/native/x86_test.syl",
    "optimizer":root/"selfhost/native/aoptimize_test.syl",
    "qualified":fixture/"qualified-root.syl",
    "empty":fixture/"empty.syl",
    "variant-extra":fixture/"variant-extra.syl",
}
provenance={}
for k,p in sources.items():
    src=json.loads((work/"provenance-verified"/f"{k}.oracle.json").read_text())
    # Exact for these reviewed graphs only: root Parser always starts, all
    # ordinary module loads dedup by canonical path, qualified control loads
    # its one canonical leaf twice using two distinct seen keys.
    rest=set(src["module_inputs_sha256"])-{str(p)}
    assert len(rest)==src["counts"][1]-1,(k,rest,src)
    if k=="qualified":
        assert len(rest)==1 and len(src["imports"])==2 and src["imports"][0][1]==src["imports"][1][1]
        initialized=6+sum(len(m[1].encode()) for m in src["imports"])
    else:initialized=6+sum(len(x.encode()) for x in rest)
    provenance[k]={f:src[f] for f in ("trace_sha256","counts","direct","clones","rewritten_kind","exact_coordinates")}
    provenance[k].update({"legacy_module_byte_steps":src["module_prefix_byte_steps"],
                          "prefix_init_module_byte_steps":initialized})
assert sum(q["direct"] for q in provenance.values())==70928
assert sum(q["clones"] for q in provenance.values())==4
summary={"provenance":provenance,"extra":json.loads((work/"extra-verified/summary.json").read_text())}
if (work/"timing/results.json").is_file():
    timer=work/"timing"
    methods=json.loads((timer/"manifest.json").read_text())
    results=json.loads((timer/"results.json").read_text())
    raw={}
    with (timer/"process.csv").open() as s:
        for r in csv.DictReader(s):
            rec=raw.setdefault((r["case"],int(r["pair"])),{"base":[],"tag":[]})
            rec[r["mode"]].append((int(r["wall_ns"]),int(r["cpu_ns"])))
    summary["timing_method"]={k:methods[k] for k in ("sha256","affinity","seed","pairs","tiny_batch","scope")}
    converted={}
    for case,res in results.items():
        pairs=[x for (k,_),x in raw.items() if k==case]
        batch=set(len(rec[mode]) for rec in pairs for mode in ("base","tag"))
        assert len(pairs)==methods["pairs"] and len(batch)==1
        n=batch.pop()
        q={"batch":n,"pairs":len(pairs),"fresh_processes":len(pairs)*n*2}
        for k,j in (("wall_ns",0),("cpu_ns",1)):
            z=res[k].copy()
            med=lambda mode:statistics.median(sum(s[j] for s in x[mode])/n for x in pairs)
            z["base_median_per_process_ns"]=med("base")
            z["prefix_median_per_process_ns"]=med("tag")
            z["paired_delta_median_per_process_ns"]=statistics.median(
                (sum(s[j] for s in x["tag"])-sum(s[j] for s in x["base"]))/n for x in pairs)
            # Report harness mode as semantic name, leaving raw data unchanged.
            for old in ("tag_median","strict_tag_wins"):
                z[old.replace("tag","prefix")]=z.pop(old)
            q[k]=z
        converted[case]=q
    summary["timing"]=converted
print(json.dumps(summary,indent=2))
