// Research model of a *narrow new campaign admission*, not a Sylor CLI parser.
// Requires canonical target and explicit math choice, and preserves existing
// macOS-only explicit mode permission. The actual compiler remains authority.
const supported=new Set(["macos-arm64","arm64","x86-64"]);
function readChoice(args,name,values) {
  let selected=null;
  for(const a of args){
    if(a==="--"||a===name)return {valid:false};
    if(a.startsWith(name+"=")){
      const v=a.slice(name.length+1);
      if(selected!==null||!values.includes(v))return {valid:false};
      selected=v;
    }
  }
  return {valid:true,value:selected};
}
function receiptPolicy(args,actual) {
  if(!Array.isArray(args)||args.some(a=>typeof a!=="string"))return null;
  let target=null;
  // This synthetic subset describes only target + policy flags: actual CLI also
  // requires source, pin, output, store, receipts etc checked by native preflight.
  for(let i=0;i<args.length;i++){
    const a=args[i];
    if(a==="--target"){if(target!==null||!supported.has(args[++i]))return null;target=args[i];}
    else if(!a.startsWith("--archimedes=")&&!a.startsWith("--archimedes-math="))return null;
  }
  if(target===null)return null;
  const m=readChoice(args,"--archimedes",["off","performance","balanced"]);
  const a=readChoice(args,"--archimedes-math",["off","on"]);
  if(!m.valid||!a.valid||a.value===null)return null;
  if(target==="macos-arm64"&&m.value===null)return null; // deliberate research requirement
  if(target!=="macos-arm64"&&m.value!==null)return null; // actual main disallows explicit modes
  const mode=m.value??"balanced";
  if(mode==="off"&&a.value==="on")return null;
  const math=a.value==="on"?1:0,level={off:0,performance:1,balanced:2}[mode];
  // 'actual' would come from native resolved selectors at capture, not caller data.
  const effectiveTarget={"macos-arm64":"macos-arm64","arm64":"linux-arm64","x86-64":"linux-x86_64"}[target];
  const resolved={target:effectiveTarget,level,math};
  if(!actual||actual.target!==effectiveTarget||actual.level!==level||actual.math!==math)return null;
  return {requestedTarget:target,requestedMode:m.value??"implicit",requestedMath:a.value,...resolved};
}
const A=(t,m,a)=>["--target",t,...(m===null?[]:["--archimedes="+m]),"--archimedes-math="+a];
const pass=[
 [A("macos-arm64","off","off"),{target:"macos-arm64",level:0,math:0}],
 [A("macos-arm64","performance","off"),{target:"macos-arm64",level:1,math:0}],
 [A("macos-arm64","balanced","off"),{target:"macos-arm64",level:2,math:0}],
 [A("macos-arm64","performance","on"),{target:"macos-arm64",level:1,math:1}],
 [A("macos-arm64","balanced","on"),{target:"macos-arm64",level:2,math:1}],
 [A("arm64",null,"off"),{target:"linux-arm64",level:2,math:0}],
 [A("arm64",null,"on"),{target:"linux-arm64",level:2,math:1}],
 [A("x86-64",null,"off"),{target:"linux-x86_64",level:2,math:0}],
 [A("x86-64",null,"on"),{target:"linux-x86_64",level:2,math:1}]
];
const x=pass[1][0],e=pass[1][1];
const refusals=[
 [[...x,"--archimedes=performance"],e],
 [[...x,"--archimedes=balanced"],e],
 [[...x,"--archimedes-math=on"],e],
 [[...x,"--archimedes-math=off"],e],
 [[...x,"--"],e],
 [[...x,"--archimedes"],e],
 [[...x,"--archimedes=fast"],e],
 [[...x,"--target","arm64"],e],
 [["--target=macos-arm64",...x.slice(2)],e],
 [["--target","macos-aarch64",...x.slice(2)],e],
 [A("macos-arm64","off","on"),{target:"macos-arm64",level:0,math:1}],
 [A("x86-64","off","off"),{target:"linux-x86_64",level:0,math:0}],
 [A("arm64","balanced","off"),{target:"linux-arm64",level:2,math:0}],
 [A("macos-arm64",null,"off"),{target:"macos-arm64",level:2,math:0}],
 [x.slice(0,-1),e],
 [x,{...e,level:2}],
 [x,{...e,math:1}],
 [x,{...e,target:"linux-arm64"}],
 [x,null],
 [A("wasm","performance","off"),{target:"wasm",level:1,math:0}],
 [[...x,"--archimedes-recurrence=plain"],e],
 [A("arm64",null,"off"),{target:"arm64",level:2,math:0}],
 [A("x86-64",null,"off"),{target:"x86-64",level:2,math:0}]
];
for(const [args,actual]of pass)if(!receiptPolicy(args,actual))throw Error("positive refused "+args);
for(const [args,actual]of refusals)if(receiptPolicy(args,actual))throw Error("negative accepted "+args);
console.log(JSON.stringify({controls:pass.length+refusals.length,passed:pass.length+refusals.length,accepted:pass.length,refused:refusals.length,native:false}));