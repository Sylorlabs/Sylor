import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {strict as assert} from 'node:assert';
const [,,fixtureDir,out]=process.argv;
const cases=JSON.parse(readFileSync(join(fixtureDir,'cases.json')));
const i64=[-9223372036854775808n,-9223372036854775807n,-4294967297n,-4294967296n,
    -2147483649n,-1n,0n,1n,2147483648n,4294967296n,4294967297n,9223372036854775806n,9223372036854775807n];
const i32=[-2147483648n,-2147483647n,-65537n,-65536n,-1n,0n,1n,65536n,65537n,2147483646n,2147483647n];
const wrap=(a,b)=>Number(BigInt.asIntN(64,a+b)<b);
const bools=(a,b)=>Number((BigInt.asIntN(64,a+b)<b)!==(a>=b));
const reuse=(a,b)=>{const u=BigInt.asIntN(32,a+b);return Number(u<=BigInt.asIntN(32,u*b));};
const id=(_a,b)=>b;
const oracle={"alias-chain-i64":wrap,"inline-i64":wrap,"alias-bound-i64":wrap,
      "ssa-reuse-i32":reuse,"bool-let-i64":bools,"alias-only-i64":id,"identity-i64":id};
function native(n,a,b,result,ret){
    const x=spawnSync(join(out,n+'.native'),[String(a),String(b)],{encoding:'utf8'});
    assert.equal(x.signal,null);assert.equal(x.stderr,'');
    const printed=[String(a),String(b)];
    if(ret!=='bool')printed.push(String(result));
    assert.deepEqual(x.stdout.trim().split(/\s+/),printed,[n,String(a),String(b)]);
    assert.equal(x.status,ret==='bool'?result:42);
}
function code(bin){
    assert.equal(bin.subarray(0,8).toString('hex'),'0061736d01000000');let i=8;
    const leb=()=>{let q=0,shift=0;for(;;){const b=bin[i++];assert(Number.isInteger(b)&&shift<28);q|=(b&127)<<shift;if(!(b&128))return q;shift+=7;}};
    let locals,ops;const sections=[];
    while(i<bin.length){
        const id=bin[i++],size=leb(),end=i+size;sections.push(id);
        if(id===10){
            assert.equal(leb(),1);const body=leb(),stop=i+body;assert.equal(stop,end);
            locals=[];
            const n=leb();
            for(let j=0;j<n;j++){assert.equal(leb(),1);locals.push(bin[i++]);}
            ops=[];
            while(i<stop){const op=bin[i++];if(op===0x20||op===0x21)ops.push([op,leb()]);else ops.push([op]);}
        }else i=end;
        assert.equal(i,end);
    }
    assert.deepEqual(sections,[1,3,7,10]);return {sections,locals,ops};
}
const report={host:{node:process.versions.node,v8:process.versions.v8},positive:{}};
let wrapCounter=0;
for(const [name,[ty,ret,_body,witness]] of Object.entries(cases.positive)){
    const bin=readFileSync(join(out,name+'.wasm'));
    const module=new WebAssembly.Module(bin);
    assert.deepEqual(WebAssembly.Module.imports(module),[]);
    assert.deepEqual(WebAssembly.Module.exports(module),[{name:'main',kind:'function'}]);
    const entry=new WebAssembly.Instance(module).exports.main;assert.equal(entry.length,2);
    let checks=0;
    const vals=ty==='i64'?i64:i32;
    for(const a of vals)for(const b of vals){
        const result=oracle[name](a,b);
        assert.equal(entry(...(ty==='i64'?[a,b]:[Number(a),Number(b)])),result,[name,String(a),String(b)]);
        native(name,a,b,result,ret);
        checks++;
        if(name==='alias-chain-i64'&&Number(a<0n)!==result)wrapCounter++;
    }
    const ir=code(bin);
    assert.equal(ir.locals.length,witness[2],name);
    if(name==='alias-chain-i64'){
        assert.deepEqual(ir.locals,[126,127]);
        assert.deepEqual(ir.ops,[[32,0],[32,1],[124],[33,2],[32,2],[32,1],[83],[33,3],[32,3],[15],[11]]);
        assert.equal(entry(9223372036854775807n,1n),1);
        assert.equal(entry(-9223372036854775808n,-1n),0);
    }
    if(name==='alias-only-i64')assert.deepEqual(ir.ops,[[32,1],[15],[11]]);
    report.positive[name]={native:checks,v8:checks,witness_let_alias_ops:witness,code:ir};
    console.log(name,checks,'paired values,',witness,'let/alias/op');
}
assert.equal(wrapCounter,36);
report.wrap_counterexamples=wrapCounter;
writeFileSync(join(out,'v8-proof.json'),JSON.stringify(report,null,2)+'\n');
