import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const d=process.argv[2];
if(!d) throw Error('pass artifact directory');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=(test,mode)=>fs.readFileSync(path.join(d,test+'.'+mode+'.wasm'));
function value(bytes) {
    const module=new WebAssembly.Module(bytes);
    const imports=Object.create(null);
    for(const i of WebAssembly.Module.imports(module)){
        assert.equal(i.kind,'function');
        imports[i.module]??=Object.create(null);
        imports[i.module][i.name]=()=>{throw Error('Unexpected host call: '+i.module+'.'+i.name);};
    }
    const instance=new WebAssembly.Instance(module,imports);
    assert.equal(typeof instance.exports.main,'function');
    return instance.exports.main();
}
const cases=[
    ['i32-narrow-8',1,42],
    ['i64-narrow-32-and-8',null,42],
    ['float-unchanged',42,42],
    ['plain-unchanged',42,42],
    ['i64-wide-unchanged',4294967338n,4294967338n],
];
for(const [name,before,after] of cases){
    const [ordinary,base,fix]=['stock','base','fix'].map(m=>read(name,m));
    assert.deepEqual(ordinary,base,name+' ordinary/focused base drift');
    assert.equal(WebAssembly.validate(base),before!==null,name+' original validation mismatch');
    if(before!==null)assert.equal(value(base),before,name+' original runtime mismatch');
    assert.equal(WebAssembly.validate(fix),true,name+' patched validation failure');
    assert.equal(value(fix),after,name+' patched runtime mismatch');
    if(before===after)assert.deepEqual(base,fix,name+' edited unaffected Wasm bytes');
    else assert.notDeepEqual(base,fix,name+' candidate did not change bytes');
    console.log(name, before===null?'rejected':String(before), '->',String(after),sha(base),sha(fix));
}
