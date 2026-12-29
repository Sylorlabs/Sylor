#!/usr/bin/env python3
"""Validate archived design and timings without running them again."""
import csv
import json
from collections import Counter
import statistics
from pathlib import Path
from campaign import CASES,N,PASSES,ROLES,dataset,require,sha,MASK

D=Path(__file__).resolve().parent
results=json.loads((D/"results.json").read_text())
orders=json.loads((D/"orders.json").read_text())
raw=(D/"paired.csv").read_bytes()
require(sha(raw)==results["paired_csv_sha256"],"raw evidence mismatch")
rows=list(csv.DictReader(raw.decode().splitlines()))
require(len(rows)==results["samples"]==200,"sample count")
samples={}
balances=Counter()
for row in rows:
    case=row["case"];block=int(row["block"]);pos=int(row["position"]);role=row["role"]
    require(role==ROLES[orders[case][block][pos]],"order/role mismatch")
    key=(case,block,role)
    require(key not in samples and int(row["calls"])==N*PASSES,"sample shape")
    require(int(row["checked_sum"])==((results["meta"]["datasets"][case]["already_verified_sum"]*PASSES)&MASK),"checksum")
    wall,thread=map(int,(row["wall_ns"],row["thread_cpu_ns"]))
    require(wall>=thread>0,"bad clock")
    samples[key]=wall,thread
    balances[case,role,pos]+=1
for case in CASES:
    dat,num,_=dataset(case)
    require(sha(dat)==results["meta"]["datasets"][case]["sha256"],"unknown input")
    require(num==results["meta"]["datasets"][case]["already_verified_sum"],"oracle checksum drift")
    for role in ROLES:
        require(all(balances[case,role,p]==2 for p in range(5)),"unbalanced order")
        for j,field in enumerate(("wall","thread_cpu")):
            measured=statistics.median(samples[case,b,role][j] for b in range(10))/(N*PASSES)
            require(measured==results["results"][case]["methods"][role][f"median_{field}_ns_per_call"],"median differs")
    for pair,expected in results["results"][case]["paired"].items():
        a,b=pair.split("/")
        rates=[samples[case,k,a][1]/samples[case,k,b][1] for k in range(10)]
        want={"median_paired_thread_cpu_ratio":statistics.median(rates),"min":min(rates),
              "max":max(rates),"faster_count":sum(x<1 for x in rates)}
        require(want==expected,"paired statistics differ")
print(f"{len(rows)} exact rows, balanced positions, complete checksums and paired summaries match; no timing rerun")
