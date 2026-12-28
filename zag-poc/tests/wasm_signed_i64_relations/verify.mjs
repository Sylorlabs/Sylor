import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {strict as assert} from 'node:assert';
const [, , fixtureDir, artifactDir] = process.argv;
const spec=JSON.parse(readFileSync(join(fixtureDir,'spec.json')));
const values=[-9223372036854775808n,-9223372036854775807n,-4294967297n,-4294967296n,
    -2147483649n,-1n,0n,1n,2147483648n,4294967296n,4294967297n,9223372036854775806n,9223372036854775807n];
const seq=values.flatMap(a=>values.map(b=>[a,b]));
const expected={eq:(a,b)=>a===b,ne:(a,b)=>a!==b,lt:(a,b)=>a<b,gt:(a,b)=>a>b,le:(a,b)=>a<=b,ge:(a,b)=>a>=b};
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=(name,arm)=>readFileSync(join(artifactDir,`${name}.${arm}.wasm`));
function parser(bin,observe=false) {
  const m=new WebAssembly.Module(bin);
  const print=[];
  const env={};
  for (const x of WebAssembly.Module.imports(m)) {
    assert.equal(x.module,'env');
    assert.equal(x.kind,'function');
    assert(['print_i32','print_i64','print_u64'].includes(x.name),x.name);
    env[x.name]=(n)=>{
      assert(observe && x.name==='print_i64','unexpected Wasm host callback');
      assert.equal(typeof n,'bigint');
      print.push(n);
    };
  }
  assert.deepEqual(WebAssembly.Module.exports(m),[{name:'main',kind:'function'}]);
  const f=new WebAssembly.Instance(m,{env}).exports.main;
  assert.equal(f.length,2);
  return {f,print};
}
function byteDiff(a,b,from,to) {
  assert.equal(a.length,b.length);
  const ch=[];
  for(let i=0;i<a.length;i++)if(a[i]!==b[i])ch.push([i,a[i],b[i]]);
  assert.equal(ch.length,1);assert.deepEqual(ch[0].slice(1),[from,to]);
  return ch[0];
}
function native(name,a,b,answer,effects=true) {
  const r=spawnSync(join(artifactDir,`${name}.native`),[String(a),String(b)],{encoding:'utf8'});
  assert.equal(r.signal,null); assert.equal(r.stderr,'');
  assert.equal(r.status,answer,`${name} ${a} ${b}`);
  if(effects)assert.deepEqual(r.stdout.trim().split(/\s+/),[String(a),String(b)],
      `native host input proof ${name} ${a} ${b}`);
}
const report={host:{node:process.versions.node,v8:process.versions.v8},pairs_per_operation:seq.length,
    values:values.map(String),relations:{},controls:{}};
for(const [name,[_op,oldOp,newOp]] of Object.entries(spec.ops)){
  const old=read(name,'stock'), fix=read(name,'exact');
  const diff=byteDiff(old,fix,oldOp,newOp);
  const fixed=parser(fix),baselineValid=WebAssembly.validate(old);
  assert.equal(baselineValid,name!=='ge');
  let failure='';
  if(!baselineValid) {
    try {new WebAssembly.Module(old);assert.fail('unexpected validation success');}
    catch(error){assert(error instanceof WebAssembly.CompileError);failure=String(error.message);assert(failure.includes('f32.eq'));}
  }
  const base=baselineValid?parser(old):null;
  let wrong=0;
  for(const [a,b] of seq){
    const win=Number(expected[name](a,b));
    assert.equal(fixed.f(a,b),win,[name,String(a),String(b)]);
    if(base && base.f(a,b)!==win)wrong++;
    native(name,a,b,win);
  }
  if(base)assert(wrong>0);
  report.relations[name]={native_ok:seq.length,patched_ok:seq.length,stock_valid:baselineValid,
    stock_wrong:baselineValid?wrong:null,stock_validation_error:failure,one_byte_delta:diff,
    stock_sha256:sha(old),patched_sha256:sha(fix)};
  console.log(name,JSON.stringify(report.relations[name]));
}
{
  const name=spec.effect,old=read(name,'stock'),fix=read(name,'exact');
  const delta=byteDiff(old,fix,85,83);
  const base=parser(old,true),patched=parser(fix,true);
  let oldWrong=0;
  for(const [a,b] of seq){
    const win=Number(a<b);
    base.print.length=0;patched.print.length=0;
    const prior=base.f(a,b);
    assert.deepEqual(base.print,[a,b]);
    assert.equal(patched.f(a,b),win);
    assert.deepEqual(patched.print,[a,b]);
    if(prior!==win)oldWrong++;
    native(name,a,b,win);
  }
  assert(oldWrong>0);
  report.controls[name]={wasm_and_native_pairs:seq.length,each_operand_once_in_order:true,
    stock_wrong:oldWrong,one_byte_delta:delta,stock_sha256:sha(old),patched_sha256:sha(fix)};
}
{
  const name=spec.typed_local,old=read(name,'stock'),fix=read(name,'exact');
  const delta=byteDiff(old,fix,91,89);
  assert(!WebAssembly.validate(old));
  const patched=parser(fix);
  for(const [a,b] of seq){
    const answer=Number(BigInt.asIntN(64,a+1n)>=b);
    assert.equal(patched.f(a,b),answer);
    native(name,a,b,answer);
  }
  report.controls[name]={wasm_and_native_pairs:seq.length,wrapped_boundary:true,
    one_byte_delta:delta,stock_sha256:sha(old),patched_sha256:sha(fix)};
}
const i32=[-2147483648,-12,-1,0,1,12,2147483647];
const fp=[-Infinity,-1.5,-0,0,1.5,Infinity,NaN];
for(const name of [...spec.passing_holdouts,...spec.scope_holdouts]){
  const a=read(name,'stock'),b=read(name,'exact');
  assert.deepEqual(a,b,`unexpected changes to ${name}`);
  const valid=WebAssembly.validate(a);
  let calls=0;
  if(spec.passing_holdouts.includes(name)){
    assert(valid);
    const fn=parser(b).f;
    if(name==='i32-gt') for(const x of i32)for(const y of i32){assert.equal(fn(x,y),Number(x>y));calls++;}
    if(name==='f32-lt') for(const x of fp)for(const y of fp){assert.equal(fn(x,y),Number(x<y));calls++;}
    if(name==='f64-ge') for(const x of fp)for(const y of fp){assert.equal(fn(x,y),Number(x>=y));calls++;}
    if(name==='i64-add') for(const [x,y] of seq){assert.equal(fn(x,y),BigInt.asIntN(64,x+y));calls++;}
    if(name==='i64-call') for(const [x,y] of seq){assert.equal(fn(x,y),x);calls++;}
  }
  report.controls[name]={byte_identical:true,baseline_valid:valid,semantic_checks:calls,sha256:sha(b)};
}
writeFileSync(join(artifactDir,'v8-proof.json'),JSON.stringify(report,null,2)+'\n');
console.log('controls',JSON.stringify(report.controls));
