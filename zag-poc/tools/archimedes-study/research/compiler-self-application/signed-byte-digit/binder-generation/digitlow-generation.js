// Hosted model only: no compiler source or generated machine code is executed.
const MIN=-(1n<<63n),MAX=(1n<<63n)-1n, I64=v=>MIN<=v&&v<=MAX;
const vals=[MIN,MIN+1n,-257n,-256n,-255n,-1n,0n,1n,255n,256n,257n,MAX-1n,MAX];
const result={cases:0,queries:0,selected:0,refused:0,selectedWrong:0,removedByVersion:0,removedByOwner:0,removedByRegion:0,removedByEscape:0,naiveWrong:{name:0,slot:0,owner:0,noBarrier:0},witness:{},isolatedFalsifiers:{}};
function run(label,ops) {
  // Runtime bindings and the sidecar are deliberately separate.
  const env=[new Map()], cells=new Map(), meta=new Map(), facts=[];
  let nextOwner=1,region=0;
  function lookup(name){for(let i=env.length-1;i>=0;--i){const o=env[i].get(name);if(o!==undefined)return o;}throw Error("missing binder")}
  function declare(name,slot,value,type="i64"){
    if(!I64(value))throw Error("input range");
    const owner=nextOwner++;
    env.at(-1).set(name,owner);cells.set(owner,value);
    meta.set(owner,{owner,version:0,slot,name,type,escaped:false});
    return owner;
  }
  function write(name,value){
    const o=lookup(name),m=meta.get(o);
    if(!I64(value))throw Error("input range");
    cells.set(o,value);m.version++;
  }
  function snapshot(o){const m=meta.get(o);return {owner:o,version:m.version,slot:m.slot,name:m.name,type:m.type}}
  function barrier(){region++}
  for(const op of ops){
    const [kind,a,b,c,d]=op;
    if(kind==="let")declare(a,b,c,d);
    else if(kind==="write")write(a,b);
    else if(kind==="digit"){
      // Original b=x&255 evaluated/stored first. x owner resolved before let.
      const xo=lookup(b),x=snapshot(xo),low=cells.get(xo)&255n;
      const bo=declare(a,c,low,d),y=snapshot(bo);
      if(x.type==="i64"&&y.type==="i64"&&!meta.get(xo).escaped)facts.push({x,y,region});
    }else if(kind==="enter"){env.push(new Map());barrier()}
    else if(kind==="leave"){if(env.length<=1)throw Error("scope");env.pop();barrier()}
    else if(kind==="address"){meta.get(lookup(a)).escaped=true;barrier()}
    else if(kind==="unknown"){barrier();if(a!==undefined){if(!I64(b))throw Error("input range");cells.set(lookup(a),b)}}
    // Unknown/unmodelled call can change a runtime cell without a tracked
    // compiler version; only the region barrier suppresses stale proof.
    else if(kind==="raw-observer"){barrier()}
    else if(kind==="join"){barrier()}
    else if(kind==="certified-disjoint-call"){/* actual direct call still executes; this model promises local operand preservation */}
    else if(kind==="query"){
      result.queries++;
      const xo=lookup(a),bo=lookup(b),x=meta.get(xo),y=meta.get(bo);
      const X=cells.get(xo),B=cells.get(bo);
      // Independent original source evaluator; only signed64 source-defined
      // counterexamples are counted. The selected rewrite is arithmetic shift.
      const difference=X-B,original=I64(difference)?difference/256n:null,rewritten=X>>8n;
      const f=facts.findLast(f=>f.x.name===a&&f.y.name===b);
      const owner=!!f&&f.x.owner===xo&&f.y.owner===bo;
      const version=owner&&f.x.version===x.version&&f.y.version===y.version;
      const scope=version&&f.region===region;
      const noEscape=scope&&!x.escaped&&!y.escaped;
      const admitted=noEscape&&x.type==="i64"&&y.type==="i64";
      if(admitted){result.selected++;if(original===null||original!==rewritten)result.selectedWrong++}
      else {result.refused++;if(f&&!owner)result.removedByOwner++;
        else if(owner&&!version)result.removedByVersion++;
        else if(version&&!scope)result.removedByRegion++;
        else if(scope&&!noEscape)result.removedByEscape++}
      const bad={name:!!f,slot:!!f&&f.x.slot===x.slot&&f.y.slot===y.slot,owner,noBarrier:version};
      if(original!==null&&original!==rewritten){
        if(label==="same slot relet different value"||label==="unknown changes x"||label==="stale b assignment")result.isolatedFalsifiers[label]={owner,version,scope,slot:bad.slot,name:bad.name,original:String(original),rewritten:String(rewritten)};
        for(const [k,accept] of Object.entries(bad))if(accept){
          result.naiveWrong[k]++;
          result.witness[k]??={label,x:String(X),b:String(B),original:String(original),rewritten:String(rewritten)};
        }
      }
      if(a===b&&admitted)throw Error("aliased query selected");
      if(kind==="query"&&c!==undefined&&admitted!==c)throw Error("expected admission "+label);
    }else throw Error(kind);
  }
  result.cases++;
}
const q=(expect)=>["query","x","b",expect], base=x=>[["let","x",0,x],["digit","b","x",1]];
for(const x of vals){
 run("direct",[...base(x),q(true)]);
 run("certified call",[...base(x),["certified-disjoint-call"],q(true)]);
 run("unrelated scalar",[...base(x),["let","z",8,0n],["write","z",2n],q(true)]);
 run("x generation",[...base(x),["write","x",x],q(false)]);
 run("b generation",[...base(x),["write","b",x&255n],q(false)]);
 run("same-slot same-name let",[...base(x),["let","x",0,x],q(false)]);
 run("nested shadow",[...base(x),["enter"],["let","x",0,x],q(false),["leave"],q(false)]);
 run("scope exit",[...base(x),["enter"],["leave"],q(false)]);
 run("branch join",[...base(x),["join"],q(false)]);
 run("raw stack observer",[...base(x),["raw-observer"],q(false)]);
 run("unknown call",[...base(x),["unknown"],q(false)]);
 run("exposed address",[...base(x),["address","x"],q(false)]);
 run("new proof after write",[...base(x),["write","x",x],["digit","b","x",1],q(true)]);
 run("new proof after barrier",[...base(x),["join"],["digit","b","x",1],q(true)]);
 run("escape sticky",[...base(x),["address","x"],["digit","b","x",1],q(false)]);
 run("narrow type",[["let","x",0,x,"i32"],["digit","b","x",1],q(false)]);
}
run("stale x assignment",[...base(-1n),["write","x",256n],q(false)]);
run("stale b assignment",[...base(256n),["write","b",1n],q(false)]);
run("same slot relet different value",[...base(-1n),["let","x",0,256n],q(false)]);
run("unknown changes x",[...base(-1n),["unknown","x",256n],q(false)]);
run("nested shadow differs",[...base(-1n),["enter"],["let","x",0,256n],q(false)]);
// Stress owner/version identities on many signed64 values with deterministic
// arbitrary bit patterns. Sample counts are not frequency or coverage claims.
let seed=0x91c5f2e3408b5a1dn;
const random64=()=>{seed=(seed*6364136223846793005n+1442695040888963407n)&((1n<<64n)-1n);return BigInt.asIntN(64,seed)};
for(let i=0;i<4096;i++){
 const x=random64(),y=random64();
 switch(i%8){
 case 0:run("random direct",[...base(x),q(true)]);break;
 case 1:run("random known call",[...base(x),["certified-disjoint-call"],q(true)]);break;
 case 2:run("random write x",[...base(x),["write","x",y],q(false)]);break;
 case 3:run("random relet x",[...base(x),["let","x",0,y],q(false)]);break;
 case 4:run("random write b",[...base(x),["write","b",y&255n],q(false)]);break;
 case 5:run("random unknown",[...base(x),["unknown","x",y],q(false)]);break;
 case 6:run("random branch",[...base(x),["join"],q(false)]);break;
 case 7:run("random recertification",[...base(x),["write","x",y],["digit","b","x",1],q(true)]);break;
 }
}
if(result.selectedWrong!==0 || !result.naiveWrong.name || !result.naiveWrong.slot || !result.naiveWrong.owner || !result.naiveWrong.noBarrier)throw Error("model check");
console.log(JSON.stringify(result,null,2));
