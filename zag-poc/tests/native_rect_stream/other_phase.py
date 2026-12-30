import pathlib,csv,statistics,sys,json
e=pathlib.Path(sys.argv[1]);rows=list(csv.DictReader((e/'clock-pairs.csv').open()));r={}
for k in sorted({x['case'] for x in rows}):
 by={}
 for q in rows:
  if q['case']==k:by.setdefault(q['role'],[]).append(int(q['wall_ns'])/1e6-int(q['kernel_ms']))
 r[k]={role:statistics.median(a) for role,a in by.items()}
print(json.dumps(r,indent=2))
