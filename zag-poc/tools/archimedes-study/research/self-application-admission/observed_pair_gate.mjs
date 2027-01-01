// Synthetic bounded measurement model, not statistical or native speed evidence.
// Durations are integer ticks. u is a predeclared absolute timer error bound.
// Every protected pair must pass; no averaging, and A/A drift is a gate not slack.
function compare(a,b) { return a.n*b.d-b.n*a.d; }
function ratio(n,d) { if(n<=0n||d<=0n) throw Error("nonpositive bound"); return {n,d}; }
function upper(candidate,reference,u){return ratio(candidate+u,reference-u);}
function max(a,b){return compare(a,b)>=0n?a:b;}
function AA(x,y,u,limit) {return compare(max(upper(x,y,u),upper(y,x,u)),limit)<=0n;}
function evaluate(plan,rows) {
  try {
    if (!Number.isInteger(plan.pairs)||plan.pairs<2||plan.pairs%2||typeof plan.u!=="bigint"||plan.u<0n) return null;
    if (!plan.aaLimit||typeof plan.aaLimit.n!=="bigint"||typeof plan.aaLimit.d!=="bigint"||plan.aaLimit.d<=0n||plan.aaLimit.n<plan.aaLimit.d||plan.reference===plan.candidate) return null;
    if (!Array.isArray(plan.metrics)||!plan.metrics.length||new Set(plan.metrics).size!==plan.metrics.length) return null;
    const expected=plan.metrics.flatMap(metric=>["before","compare","after"].flatMap(phase=>Array.from({length:plan.pairs},(_,pair)=>({metric,phase,pair,order:pair%2?"BA":"AB"}))));
    if (rows.length!==expected.length) return null;
    const bounds=new Map();
    for (let i=0;i<expected.length;i++){
      const e=expected[i],r=rows[i];
      if(e.metric!==r.metric||e.phase!==r.phase||e.pair!==r.pair||e.order!==r.order||
         r.reference!==plan.reference||r.candidate!==(e.phase==="compare"?plan.candidate:plan.reference)||
         typeof r.a!=="bigint"||typeof r.b!=="bigint"||r.a<=plan.u||r.b<=plan.u) return null;
      if(e.phase!=="compare"){
        if(!AA(r.a,r.b,plan.u,plan.aaLimit))return null;
      }else{
        const candidate=e.order==="AB"?r.b:r.a, reference=e.order==="AB"?r.a:r.b;
        const bound=upper(candidate,reference,plan.u);
        if(compare(bound,{n:1n,d:1n})>0n)return null;
        bounds.set(e.metric, bounds.has(e.metric)?max(bounds.get(e.metric),bound):bound);
      }
    }
    return bounds;
  }catch{return null;}
}
const p={metrics:["bootstrap","parser"],pairs:4,u:1n,aaLimit:ratio(103n,100n),reference:"G1",candidate:"G2"};
const fixtures=p.metrics.flatMap(metric=>["before","compare","after"].flatMap(phase=>Array.from({length:p.pairs},(_,pair)=>{
 const order=pair%2?"BA":"AB"; const ref=1000n; const cand=phase==="compare"?980n:1001n;
 return {metric,phase,pair,order,reference:"G1",candidate:phase==="compare"?"G2":"G1",a:order==="AB"?ref:cand,b:order==="AB"?cand:ref};
})));
function altered(i,patch){return fixtures.map((r,k)=>k===i?{...r,...patch}:r);}
const good=evaluate(p,fixtures);
if(!good||good.size!==2||compare(good.get("parser"),ratio(981n,999n))!==0n)throw Error("strict bound mismatch");
const tests=[
 ["missing row",p,fixtures.slice(1)],
 ["extra rerun",p,fixtures.concat(fixtures[0])],
 ["reorder",p,[fixtures[1],fixtures[0],...fixtures.slice(2)]],
 ["wrong order",p,altered(1,{order:"AB"})],
 ["candidate substituted",p,altered(4,{candidate:"old"})],
 ["reference substituted",p,altered(4,{reference:"old"})],
 ["A/A wrong compiler",p,altered(0,{candidate:"G2"})],
 ["A/A before unstable",p,altered(0,{b:1100n})],
 ["A/A after unstable",p,altered(8,{b:1100n})],
 ["repeated metric", {...p,metrics:["bootstrap","bootstrap"]},fixtures],
 ["one bad pair",p,altered(4,{b:1001n})],
 ["equal ticks inconclusive",p,altered(4,{b:1000n})],
 ["wrong timer type",p,altered(4,{b:980})],
 ["timer below resolution",p,altered(4,{b:1n})],
 ["negative uncertainty",{...p,u:-1n},fixtures],
 ["invalid A/A limit",{...p,aaLimit:{n:1n,d:0n}},fixtures],
 ["same image cannot be distinct candidate",{...p,candidate:"G1"},fixtures]
];
for(const [name,plan,rows]of tests){if(evaluate(plan,rows)!==null)throw Error(name);}
console.log(JSON.stringify({controls:tests.length+1,passed:tests.length+1,upperParser:good.get("parser").n.toString()+"/"+good.get("parser").d.toString(),native:false}));
