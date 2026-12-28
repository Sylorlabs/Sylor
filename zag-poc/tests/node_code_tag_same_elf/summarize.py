#!/usr/bin/env python3
"""Summarize same-image copy contrasts without turning A/A into correction."""
import argparse,csv,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('evidence',type=Path)
a=p.parse_args()
e=a.evidence
counts=json.loads((e/'preflight.json').read_text())
results=json.loads((e/'results.json').read_text())
m=json.loads((e/'manifest.json').read_text())
with (e/'process.csv').open() as s: samples=len(list(csv.DictReader(s)))
rows=sum(x['rows'] for x in counts.values())
direct=sum(x['direct'] for x in counts.values())
clones=sum(x['clones'] for x in counts.values())
assert (rows,direct,clones)==(70932,70928,4)
summary={'samples':samples,'timed_elf_sha256':m['shared_timed_elf'],
 'all_provenance_rows':rows,'direct_marks':direct,'clones':clones,
 'modeled_payload_word_loads_removed':28*direct,
 'modeled_payload_word_stores_removed':28*direct,'cases':{}}
for k,v in results.items():
 q=summary['cases'][k]={}
 for contrast,r in v.items():
  a0=q[contrast]={}
  for key in ('wall_ns','cpu_ns','user_ns'):
   a0[key]={field:t for field,t in r[key].items()}
print(json.dumps(summary,indent=2))
