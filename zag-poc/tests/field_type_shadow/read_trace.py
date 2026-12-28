#!/usr/bin/env python3
"""Analyze compiler stderr for exact formal field shadow evidence; not a timing."""
from pathlib import Path
import argparse,csv
p=argparse.ArgumentParser()
p.add_argument('logs',nargs='+',type=Path)
p.add_argument('--csv',type=Path)
a=p.parse_args()
results=[]
for file in a.logs:
    facts=[]; total=None
    for line in file.read_text().splitlines():
        v=line.split('|')
        if v[0]=='FIELD':
            assert len(v)==14, (file,line)
            fact_id=int(v[1]); owner=v[2]; slot=int(v[3]); base=v[4]; names=(v[5],int(v[6]),v[7])
            ty=v[8]; origin=int(v[9]); exact=int(v[10]); used,agree,refuse=map(int,v[11:14])
            assert fact_id==len(facts) and slot>=0 and names[1]>=0 and exact in (0,1) and used==agree+refuse
            facts.append((fact_id,owner,slot,base,*names,ty,origin,exact,used,agree,refuse))
        elif v[0]=='FIELD_TOTAL':
            assert len(v)==5 and total is None
            total=tuple(map(int,v[1:]))
    assert total is not None,file
    offered,dropped,ordinary,unmatched=total
    observed=sum(x[-3] for x in facts)
    assert len(facts)+dropped==offered,file
    assert observed+unmatched==ordinary,(file,observed,unmatched,ordinary)
    hits=[x for x in facts if x[-2]>0]
    rejected=[x for x in facts if x[-1]>0]
    used=sum(x[-2] for x in facts)
    print(file.name,'offered',offered,'dropped',dropped,
          'retained',len(facts),'positive sites',len(hits),
          'positive uses',used,'repeat queries',used-len(hits),
          'refused sites/uses',len(rejected),sum(x[-1] for x in facts),
          'unmatched legacy',unmatched,'legacy ordinary total',ordinary,
          'exact origin positive',sum(x[-4]==1 for x in hits))
    for v in facts: results.append((file.name,*v))
if a.csv:
    with a.csv.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('log','fact_id','owner','formal_zero_idx','formal','struct','field_zero_idx','field','raw_type',
                    'origin_id','origin_exact','visits','exact_agree','refused'))
        w.writerows(results)
