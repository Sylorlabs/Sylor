import fs from "node:fs";
const [path]=process.argv.slice(2);
const bytes=fs.readFileSync(path);
if(!WebAssembly.validate(bytes))throw new Error("invalid Wasm");
const module=new WebAssembly.Module(bytes);
const imports=WebAssembly.Module.imports(module);
const exports=WebAssembly.Module.exports(module);
const print=()=>{throw new Error("unexpected print");};
const {exports:api}=new WebAssembly.Instance(module,
   {env:{print_i32:print,print_i64:print,print_u64:print}});
console.log(JSON.stringify({value:api.main(),imports,exports,engine:process.versions.v8,node:process.version}));
