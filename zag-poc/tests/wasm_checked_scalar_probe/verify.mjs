import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {strict as assert} from 'node:assert';
const [,,fixtureDir,out]=process.argv;
const cases=JSON.parse(readFileSync(join(fixtureDir,'cases.json')));
const i64=[-9223372036854775808n,-9223372036854775807n,-4294967297n,-4294967296n,
    -2147483649n,-1n,0n,1n,2147483648n,4294967296n,4294967297n,9223372036854775806n,9223372036854775807n];
const i32=[-2147483648n,-2147483647n,-65537n,-65536n,-1n,0n,1n,65536n,65537n,2147483646n,2147483647n];
const as64=x=>BigInt.asIntN(64,x);
const as32=x=>BigInt.asIntN(32,x);
const oracle={
    "wrapped-i64":(a,b)=>Number(as64(a+b)<b),
    "wrapped-i64-submul":(a,b)=>as64(as64(a-b)*b),
    "wrapped-i32":(a,b)=>Number(as32(a*b)>=a),
    "wrapped-i32-ret":(a,b)=>Number(as32(as32(a+b)-b)),
    "bool-composition":(a,b)=>Number((as64(a+b)<b)!==(as64(a-b)>=a)),
    "param-identity":(_a,b)=>b,
};
const relations={eq:(a,b)=>a===b,ne:(a,b)=>a!==b,lt:(a,b)=>a<b,
    gt:(a,b)=>a>b,le:(a,b)=>a<=b,ge:(a,b)=>a>=b};
for(const width of ['i32','i64'])for(const [name,fn] of Object.entries(relations)){
    oracle[`${width}-relation-${name}`]=(a,b)=>Number(fn(a,b));
}
function load(f,expectedImports){
    const m=new WebAssembly.Module(f);
    const ims=WebAssembly.Module.imports(m);
    assert.equal(ims.length,expectedImports);
    for (const x of ims){
        assert.equal(x.module,'env');
        assert.equal(x.kind,'function');
        assert(['print_i32','print_u64','print_i64'].includes(x.name));
    }
    assert.deepEqual(WebAssembly.Module.exports(m),[{name:'main',kind:'function'}]);
    const no=()=>{throw new Error('unexpected legacy callback');};
    const main=new WebAssembly.Instance(m,{env:{print_i32:no,print_u64:no,print_i64:no}}).exports.main;
    assert.equal(main.length,2);
    return main;
}
function native(n,a,b,result,ret){
    const x=spawnSync(join(out,n+'.native'),[String(a),String(b)],{encoding:'utf8'});
    assert.equal(x.signal,null);assert.equal(x.stderr,'');
    const printed=[String(a),String(b)];
    if(ret!=='bool')printed.push(String(result));
    assert.deepEqual(x.stdout.trim().split(/\s+/),printed,[n,String(a),String(b)]);
    assert.equal(x.status,ret==='bool'?result:42);
}
// Independent very small binary reader for this closed fixture only.
function decode(bin){
    assert.equal(bin.subarray(0,8).toString('hex'),'0061736d01000000');
    let i=8;
    const leb=()=>{let q=0,shift=0;for(;;){const b=bin[i++];assert(Number.isInteger(b)&&shift<28);q|=(b&127)<<shift;if(!(b&128))return q;shift+=7;}};
    let locals,ops;const sections=[];
    while(i<bin.length){
        const id=bin[i++],size=leb(),end=i+size;
        sections.push(id);
        if(id===10){
            assert.equal(leb(),1);const body=leb(),stop=i+body;assert.equal(stop,end);
            locals=[];
            const n=leb();
            for(let j=0;j<n;j++){assert.equal(leb(),1);locals.push(bin[i++]);}
            ops=[];
            while(i<stop){
                const op=bin[i++];
                if(op===0x20||op===0x21)ops.push([op,leb()]);
                else ops.push([op]);
            }
        }else i=end;
        assert.equal(i,end);
    }
    assert.deepEqual(sections,[1,3,7,10]);
    assert.deepEqual(locals,[126,127]);
    assert.deepEqual(ops,[[0x20,0],[0x20,1],[0x7c],[0x21,2],[0x20,2],[0x20,1],[0x53],[0x21,3],[0x20,3],[0x0f],[0x0b]]);
    return {sections,locals,ops};
}
const report={version:{node:process.versions.node,v8:process.versions.v8},positive:{},primary:{}};
for(const [name,[typ,ret]] of Object.entries(cases.positive)){
    const bin=readFileSync(join(out,name+'.wasm'));
    const got=load(bin,0);
    const vals=typ==='i64'?i64:i32;
    let runs=0,oldWrong=0,overflow=0,anti=0;
    const old=name==='wrapped-i64'?load(readFileSync(join(out,name+'.stock.wasm')),3):null;
    for(const a of vals) for(const b of vals){
        const n=typ==='i64'?[a,b]:[Number(a),Number(b)];
        const answer=oracle[name](a,b);
        assert.equal(got(...n),answer,[name,String(a),String(b)]);
        native(name,a,b,answer,ret);
        if(old){
            if(old(a,b)!==answer)oldWrong++;
            if(as64(a+b)!==a+b)overflow++;
            if(Number(a<0n)!==answer)anti++;
        }
        runs++;
    }
    report.positive[name]={native:runs,v8:runs,host_imports:0,physical_return:ret==='i64'?'i64':'i32'};
    if(old){
        assert(oldWrong>0&&overflow>0&&anti>0);
        assert.equal(got(9223372036854775807n,1n),1);
        assert.equal(got(-9223372036854775808n,-1n),0);
        report.primary={ordinary_stock_wasm_wrong:oldWrong,overflow_pairs:overflow,
          disproves_sign_a_shortcut:anti,code:decode(bin),
          max_plus_one_less_than_one:1,min_minus_one_less_than_minus_one:0};
    }
    console.log(name,runs,'native and V8 pairs');
}
writeFileSync(join(out,'v8-proof.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report.primary));
