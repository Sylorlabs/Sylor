#!/usr/bin/env python3
"""Static bounded V2 source demonstration, no compiler invocation."""
from pathlib import Path
from tempo_model import cases,build
import json
ROOT=Path(__file__).resolve().parent
modes=cases()[:3]; lines=['@import("../std/rt.syl")','']
admitted=[]
for sc,(m,k) in enumerate(modes):
    segs=build(m)
    marked=all(s.admitted and max(s.P,s.A,s.D)<=10**9 for s in segs)
    admitted.append(marked)
    if marked:
        for j,s in enumerate(segs):
            lines += [f'fn frame_{sc}_{j}(d:i32)i64 @exact_rational_runtime {{',
                      f'    let numerator=d*{s.A}.0+{s.P}.0;',
                      f'    let position=numerator/{s.D}.0;',
                      '    let whole:i64=position;return whole;','}']
lines += ['fn marker_frame(scene:i32,seg:i32,d:i32)i64 {']
for sc,(m,k) in enumerate(modes):
    if admitted[sc]:
        for j,s in enumerate(build(m)):
            lines += [f'    if(scene=={sc} && seg=={j}){{return frame_{sc}_{j}(d);}}']
lines += ['    return 0-1;','}','fn has_marker(scene:i32)bool {',
          '    return scene==0 || scene==2;','}']
# 0 start,1 next start/horizon+1,2 D,3 q0,4 r0,5 qstep,6 rstep,
# 7 BPM numerator,8 BPM denominator,9 rate,10 PPQ,11 horizon.
lines += ['fn fact(scene:i32,seg:i32,field:i32)i64 {']
for sc,(m,k) in enumerate(modes):
    for j,s in enumerate(build(m)):
        end=s.end if j+1<len(m.changes) else m.horizon+1
        fields=[s.start,end,s.D,s.q0,s.r0,s.qstep,s.rstep,
                s.bpm.numerator,s.bpm.denominator,m.rate,m.ppq,m.horizon]
        lines += [f'    if(scene=={sc} && seg=={j}){{']
        for f,v in enumerate(fields):lines.append(f'        if(field=={f}){{return {v};}}')
        lines.append('    }')
lines += ['    return 0-1;','}']
lines.append((ROOT/'fixture-body.fragment.syl').read_text())
out=ROOT/'fixture';out.mkdir(exist_ok=True)
(out/'main.syl').write_text('\n'.join(lines)+'\n')
(out/'sylor.mod').write_text('name = "xrl-variable-tempo-holdout"\nedition = "2027"\n')
s=build(modes[1][0])[-1]
(out/'refuse-v2-large-bias.syl').write_text(f'''fn frame(d:i32)i64 @exact_rational_runtime {{
    let numerator=d*{s.A}.0+{s.P}.0;
    let position=numerator/{s.D}.0;
    let whole:i64=position;return whole;
}}
fn main()i32 {{return frame(0) as i32;}}
''')
(out/'source-scopes.json').write_text(json.dumps(dict(marked_by_scene=admitted,cases=[m.version for m,_ in modes],
    native_marker_count=sum(len(m.changes) for (m,_),ok in zip(modes,admitted) if ok),
    refusal_expected_p=s.P,refusal_expected_d=s.D,scope="source-only, no native compile"),indent=2)+'\n')
assert admitted==[True,False,True]
