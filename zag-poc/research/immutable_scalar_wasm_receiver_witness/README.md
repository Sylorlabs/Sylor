# Archimedes / Sylor: immutable receiving-host scalar Wasm artifact witness

Status: **research-only source/metadata witness, no native or external runtime execution, no new binary construction, no source change.** The new step is an exact ABI relation and receiving-host evidence contract for two already-authored, ordinary, trusted scalar fixtures. It does not build, activate, sign, alter, distribute, or execute an artifact, bypass a loader or existing strict compiler gate, or claim one native file can execute across OS loader formats, CPU ISAs, or ternary hardware.

## Exact origin source and distinct prior work

Repo Sylorlabs/Sylor, codex/sylor-2027, commit 15d99cf62a4524f04584da029fc48a5fa7acc44e, tree e84e43ccfc6432bbda218959ff095d80f9e2b8cb, sole parent 7b821716594793f98f336d9b37b56a2552d5777e. Actual recursive tree 4,147 entries, untruncated. Read exact source and prior research via origin. No actual SDK/workspace/native/runtime/user account or credential access. Existing release/default and strict purity HOLD preserved.

| Exact origin path | Bytes | Git blob | Raw SHA-256 |
|---|---:|---|---|
| zag-poc/docs/UNIVERSAL.md | 19273 | de103d3a40cd38366543dfcd2d2eb1dd93d53ffc | 6c9a8b04abccb7918afe92e9813055ab1685e06f168b556d210d3c911c2c3c1d |
| zag-poc/selfhost/native/native_platform.syl | 536 | dddd1a7fe6db1118316e7ee67eafe8ac8e8c7223 | 6ad3d21a742f363ef9c28f200ab7098d82d8bea7ad49a379bd3a25a59a572024 |
| zag-poc/selfhost/native/universal_format.syl | 11276 | 93df26a8ca76afdd10846e9819e45be6050afb9e | 37d2bb31f7a0f2afd4005615375022d16b2e3c5f78dae4392409952c082a44cc |
| zag-poc/selfhost/native/universal.syl | 30760 | 28709a4de2fb08ddaa4ebbb5d4a6a3a465b3466c | 0a7e72260e48366f7c096e13b8a4c2a8e100da7c95bb67e3e6d3e14149df95c8 |
| zag-poc/selfhost/native/universal_launch.syl | 22796 | 716595ca492a8a4408b1c63f3ab87ba1b19e53b1 | 078d79d28236159cf62556efa72ee76227cd7855fa9158a53aca4a18d1662fb6 |
| zag-poc/selfhost/native/universal_wasm.syl | 16059 | 3de9ce2774cb3360a615152db234ddfd2145a286 | cbc5c3b13ac70fe280c58ccef9e03f1f73a18dca2bbbc5bcc51adaafef4747c9 |
| zag-poc/selfhost/native/wasm.syl | 86807 | fb5157cacb0a87b0af53dff38a143276ab5f7429 | b24d026cbf5e077e92844164c96f92ea1c97909f3d5e66216b70f0eaa7ce0b6e |
| zag-poc/examples/portable_frost/main.syl | 1041 | 0c85713cfb970ef7c675d24eb871e2ae07f41213 | 20ed24c1e59f9589e2c7d9782228d97d5235afc61e597d0fed739dbdde638561 |
| zag-poc/tests/wasm_fixture/scalar/main.syl | 2261 | 8ac52a47bd1ac5ca62c167b286826ad9e5ee86ea | 00c39128a559d7ac4069124273263ccf39f404aefb2d5b4d89af411de5dc4580 |
| zag-poc/tests/wasm_fixture/scalar/native.syl | 815 | 686c9540e84a5ed42dbe1acfd962abe4dc57b101 | d706100655ff534dae5a3d6189d0f54e2e0b4cfcb0aef3d6f3f7037e28b25fa2 |
| zag-poc/tests/wasm_fixture/decode.syl | 12171 | b2ae832cedf2ba1afdab6147942c64af741cd464 | 84e19844a4799d9ff78f83f51b2580c3f2007c16a6fef5d6ff58684fdee07d3f |
| zag-poc/tests/wasm_fixture/verify.syl | 16589 | 01895e49262226b60a8738a6c5936de6cd8bc484 | ac53e1cd25293a97da66ec0bc19dfbc055b645db32cbc86a73a2f557015abebc |
| zag-poc/tests/run_archimedes_universal_wasm.sh | 6181 | 54c52c2924b41921bd5a4a881e5fa9d150fd22a0 | be45b9cefa981599e0a8b8f724a9cee5ebff6260011c045ea3a26f953f31a1d9 |
| zag-poc/tests/run_archimedes_universal_exec.sh | 7181 | 38f2fe744fcbd00bb54ba7d85155cd83ad3b69c3 | c07bccadcfa7c921002795fdf554fa3e9dba6110678dfa509ed7cd770b0940b3 |
| zag-poc/tests/wasmtime_run.sh | 1449 | 88c99b0f16320cddec1811a54b0aeff0ea1d3fb3 | f534377a18fc07ae13d506c72d73aebd6aab1a90e4e8e176cef0163b733c05d8 |
| zag-poc/research/portable_wasm_emitted_profile/README.md | 2189 | fb976e9282885c3457813023ac6a88760d842c77 | 87543de3d30d9d21c5be046067194dec5a4ef520cba63457746c7ff707c15b88 |
| zag-poc/research/portable_wasm_emitted_profile/scalar_observation_v2_replacement.json | 3846 | e395201d231c9f6be297898469d6cd27f69a8d08 | a5791be76f06a728e1ae070bc6d415b44883782f975a1f750fe826cb6c3320bc |
| zag-poc/tools/archimedes-study/research/compiler-self-application/adaptive-portable-package-admission-proposal.md | 32831 | 28b0538e22cef2cc6cb637e3846bd3b1945610a9 | 7dc2236f5ba5b2bff3d601f526e1dcc2069f7a3aea03c534b8e1649554ecae1b |
| zag-poc/tools/archimedes-study/research/compiler-self-application/adaptive-feature-receipt/README.md | 14896 | 8225334e9ca07a8563ba0796dd53c72f7a2f8e16 | 461222ac684c673768c47cb6026051ee4a7e37300d9b4e92b3c09e973cb9be08 |
| zag-poc/tools/archimedes-study/research/compiler-self-application/adaptive-checker-core/LINUX-ACTUAL-RECEIPT.md | 8175 | 5f0c6f42bfe28cb2bfac5f33c9704224d8ac7e27 | 752f44037df4abae15ec1ecc8d96510d5d63b760eac1e1d14f443520ca1cc675 |

The pinned tree under zag-poc/tests/wasm_invoke_host contains only its directory (tree c3d39b44c0bcce34ab02f11d1a010c5940e885dc) and .gitignore (blob a6f89c2da7a029afa02b6e7a2bf80ad34958a311). Do not assert the Rust host can be rebuilt from current pinned source. Existing tests/wasmtime_run.sh requires externally installed Wasmtime and a local Rust executable/build, invokes the ordinary main-return convention with print stubs, and is not a two-public-export receiving-host acceptance gate for this scalar package. No fetching/running it.

Previous actual adaptive-checker-core Linux receipt proves historical source package and native sub-checker on one Linux x86-64 research compiler, not this neutral artifact or a second host. Prior adaptive-portable-package-admission proposal already covers path validation, explicit host support, signature plus exact immutable snapshot and legitimate native wrappers. Prior adaptive-feature-receipt covers CPU profile/policy/cache authority. Prior inert portable_wasm_emitted_profile V2 observes admitted declaration count, explicit export order, symbol index/name, type-index bounds, code-body lengths, imports and memory in completed emitter metadata. It does not independently decode serialized bytes, establish type signature selected by each export or execute one unchanged artifact on legitimate independently selected receiving hosts. That proposal remains unbuilt/unactivated. This new research is deliberately separate: exact receiving-host ABI-join witness for one source-specific neutral immutable artifact per ordinary fixture, not a new authority gate/emitter patch or package parser change.

## Actual current portability and specific structural gap

- docs/UNIVERSAL.md and universal_format.syl define canonical source package with checksum (not publisher authentication), not universal native instructions. The package carries project-relative source/resources; a compatible Archimedes host builds distinct native executables. native_platform.syl 4–10 exposes three host IDs (Linux x86-64, macOS ARM64, Linux ARM64); universal.syl 568–579 and universal_launch.syl retain separate ELF/Mach-O restrictions. Windows or Intel Mac native compilation is not established. Historical docs describe prior source/native behavior, not new proof.
- universal.syl 548–565 calls existing decimal validation, strict single-unit profile check, prepared-unit checks and actual shared emitter before writing restricted non-executable Wasm data. No new host runtime/dynamic-loader path.
- universal_wasm.syl 271–335 requires ordinary functions with i32 parameters and result, no effects/capabilities/generics/externs; native no-parameter main exists but is omitted from exports, at least one other explicit public function required. Lines 337 onwards require single strict source module without imports/resources. Profile forbids unsupported operations. It does not set a four-parameter cap; do not infer this from the separate verifier's fixture-specific limits.
- wasm.syl 77–85 and 584 onwards preserve an ordinary scalar i32 as one i32 parameter (fixture has no structs/unions). 1223–1239 appends one type in registration order, 1261–1278 assigns function/type indices, 2080–2097 gathers declarations, 2196–2296 serializes type, optional imports, function, optional memory, export and code sections. The admitted memoryless/import-free current emitter family therefore expects sections 1,3,7,10 in exact order, one type entry for each defined function, and exact public order/function indices. This is a **pinned emitter-family witness, not a general Wasm validity rule**; other valid Wasm may share type entries or use additional legal sections/orderings. Internal names/body identity cannot be inferred without a name section (none emitted here). Independent standard validation, exact bytes and actual behavioral proof remain separate.
- tests/wasm_fixture/decode.syl 98–137 already models type-section/function-type-index, but caps counts at 16 and parameters at four for its bounded fixture only. 149–179 validates export count/kind/unique names and function index; 260–284 fixed section layout. verify.syl dispatches known Frost and Scalar export calls. This first-party interpreter is not a general independent standard Wasm validator; its 2026 helper and fixture limits must not be generalized.
- run_archimedes_universal_wasm.sh 36–39 compiles Frost twice and compares within the same host. 52–70 builds that local verifier, compares native with expected transcript. It explicitly uses --no-analyze for legacy fixture helper/native probe paths (52,65); do not use them as the requested new strict authority gate. run_archimedes_universal_exec.sh packs source then prepares distinct native target files. Neither constitutes fresh proof of the *same produced scalar Wasm artifact* validated by independent standard receiving-host runtimes on Windows, Linux and macOS.

New structural relation: for exact declared public name n and arity a, export section maps n to defined function index f, function section f to type index t, type section t to ordered params and result. Proving f/t in range and name/order does not prove the selected arity or result. Exact source-specific public declaration index is also needed to distinguish another definition with the same type. Require n and f against these frozen fixtures' original declaration order; actual decoded t must resolve (i32 repeated a, i32). Require exact current emitter topology only when claiming this pinned family. This proves a structural ABI fact only on independently validated actual bytes. It does not prove internal bodies, application semantics, security, publisher trust or general runtime compatibility. Do not substitute nominal type/count metadata for actual serialized ABI standard validation.

## Exact expected fixture interfaces and result vectors

Derived from actual authored source, not observed binary output. Current emitter source gives declaration registration order; future artifact must independently establish observed index mapping.

| Fixture | Expected defined function index/name/arity | Exact ordered public export map |
|---|---|---|
| Frost | 0 clear_frost(2); 1 frost_unlocked(1); 2 main(0) | clear_frost→0, frost_unlocked→1 |
| Scalar | 0 logic(2); 1 bounded_truth(1); 2 sum(1); 3 arithmetic(2); 4 main(0) | logic→0, arithmetic→3 |

All declared parameter/result i32, exactly one result, code body count three/five. Neither exports main. No import environment, start function, memory, table or host I/O for this specific profile. Do not execute arbitrary packages based on this claim.

Frost existing verify.syl fixture_run_frost repeats two separate control states. Each step invokes clear_frost then frost_unlocked on that result. Ordered arguments: (0,59), (0,20), (left,1), (right,1), (left,2147483647), (right,-1), (-1,1). Existing source's expected 14 lines. Scalar fixture_run_scalar calls logic(0,10000), logic(1,2), logic(1,0), logic(2,2), arithmetic(0,2147483647), arithmetic(1,2147483647), arithmetic(2,0), arithmetic(3,2147483647), arithmetic(4,7), arithmetic(4,2), arithmetic(5,12), arithmetic(5,-12), arithmetic(6,-2147483648). Existing run_archimedes_universal_wasm.sh 56/68 provide exact expected vectors, and scalar/native.syl's 13 calls corroborate intended sequence. No actual execution repeated.

Frost expected signed decimal transcript (14 lines):
```text
59
0
20
0
60
1
21
0
100
1
21
0
0
0
```

Scalar expected signed decimal transcript (13 lines):
```text
2
1
0
2
-2147483648
1
1
1
5
2
12
-12
-2147483648
```

Receiver reports must use typed signed i32 result, canonical ASCII decimal and LF after each value including last, no locale or raw untyped coercion. If real runtime exposes typed bit-pattern wrapper, independently verify signed i32 conversion first; do not reinterpret arbitrary inputs or guess. Preserve exact output bytes independent of console CRLF. These are source expectations only, not newly produced runtime outputs.

## New actual metadata model (no binary construction/runtime)

Executed exact pure in-tool JavaScript model below, synthetic plain metadata only: 2 constructive expected shapes, 39 distinct HOLD controls, 8 signed-transcript controls, all matching expectations. No Wasm bytes/code bodies created or interpreted. Field standardValidation is a stipulated model premise only, never validator success or supplied-manifest authority. Real standard validator must independently inspect actual bytes. Positive shapes use same expected source facts as checks and are consistency only, not independent binary evidence. The in-range wrong-arity binding fails the export→function→type relation. Same-signature wrong export target separately fails exact source declaration index. Same-arity private function-type index order is pinned topology, not proof of body identity or generic Wasm invalidity. Distinct controls cover independent validation absent, wrong profile, imports, memory, start, exact section order/presence, type/count/index/arity/result, export count/name/kind/order/definition, sparse synthetic metadata and signed boundaries. No actual framing validation, byte safety, CPU/OS ABI, signer trust, external runtime or test claim.

## Future real evidence contract (HOLD now)

1. Under legitimate authorized standard strict compiler, preserve exact existing purity/source/ownership/gates and build the exact fixture to ordinary restricted scalar Wasm once per fixture. Seal exact source, producer tool/lineage, payload length/SHA and readback, original source contract and output custody. No no-analyze, substituted compiler, permission workaround, fake binary, changed signature, alternate loader, unsigned downgrade or altered source to gain admission. Strict/native HOLD remains. Digest proves byte identity, not publisher authority; prior separate signed-payload/out-of-band trust design remains necessary for wider distribution.
2. Freeze each produced payload as immutable non-executable Wasm data. At each legitimately available receiving host, read the identical exact bytes once into bounded owned immutable snapshot; verify length/digest from independent trusted producer custody and run vetted independently standards-conformant parser/validator/runtime on those same bytes before instantiation. Obtain actual type/function/export/census relation independently from parsed actual bytes rather than compiler metadata or a handwritten broad loader. Require exact source-specific profile and all original gates. Never trust the model's standardValidation field or reopen a different pathname. No imports/start/memory or host capabilities for these fixtures. If receiving runtime cannot expose required full structural relation or verified validation, hold its row.
3. On each ordinary installed standard runtime, invoke only the exact trusted known public fixture calls through the normal supported embedding API. Retain existing owned bounded execution, fuel/deadline, isolation and strict controls; actual success/error/exit, canonical exact transcript, runtime identity/version/CPU/OS and artifact digest before/after. No receiver recompilation or per-host payload substitution. Separate optional producer experiment may compare independently-built output bytes on authorized compiler hosts; this is not a substitute for same-payload receiver evidence.
4. Claim only individually passed exact host rows (e.g. legitimate standard-runtime Linux x86-64 and ARM64, macOS ARM64/x86-64, Windows x86-64/ARM64 as actually available and verified). No new Windows native compiler, Intel Mac native compiler, native signature, no-runtime universal OS launch, native performance, or ternary proof. OS-native ELF/Mach-O/PE loader, ABI/signing and actual host runtime/wrapper remain separate legitimate installed artifacts; no signed artifact mutation or hidden adaptive rewrite. One neutral Wasm data file with installed runtime is not one standalone native executable. Ternary requires genuine separate future semantic/runtime/ISA support. No evidence claim for unavailable hosts.

## Exact pure metadata model body
UTF-8 8540 bytes, SHA-256 cc1b754d3b4c29949d211f9afca0382dda7d6144630e5d0c1df6022ddbb4f4b1. Replay as new Function(body)(), using exact characters between fence lines, without terminal LF in body. No file or runtime IO or binary generation.
```javascript
// Metadata-only model for two ordinary, already-authored scalar fixture contracts.
// No Wasm bytes, executable bodies, loader, external runtime, file I/O, or compilation.
const contracts={
  frost:{
    functions:[['clear_frost',2],['frost_unlocked',1],['main',0]],
    exportNames:['clear_frost','frost_unlocked'],
    expectedSigned:[59,0,20,0,60,1,21,0,100,1,21,0,0,0]
  },
  scalar:{
    functions:[['logic',2],['bounded_truth',1],['sum',1],['arithmetic',2],['main',0]],
    exportNames:['logic','arithmetic'],
    expectedSigned:[2,1,0,2,-2147483648,1,1,1,5,2,12,-12,-2147483648]
  }
};
const list=(x)=>Array.isArray(x);
const eq=(a,b)=>{if(!list(a)||!list(b)||a.length!==b.length)return false;for(let i=0;i<a.length;i++){if(!Object.hasOwn(a,i)||!Object.hasOwn(b,i)||a[i]!==b[i])return false;}return true;};
const isIndex=(n,len)=>Number.isInteger(n)&&n>=0&&n<len;
const clone=(x)=>JSON.parse(JSON.stringify(x));
function expectedMetadata(c) {
  return {
    standardValidation:'stipulated-yes', // fixture premise only, not observed runtime validation
    profile:'current-frozen-scalar-fixture',
    sections:[1,3,7,10],
    imports:0,memory:0,start:false,
    types:c.functions.map(f=>({params:Array(f[1]).fill('i32'),results:['i32']})),
    functionTypes:c.functions.map((_,i)=>i),
    exports:c.exportNames.map(name=>({name,kind:'function',index:c.functions.findIndex(f=>f[0]===name)})),
    codeBodyCount:c.functions.length
  };
}
function witness(c,m) {
  if (m.standardValidation!=='stipulated-yes') return 'HOLD-independent-validation';
  if (m.profile!=='current-frozen-scalar-fixture') return 'HOLD-profile';
  if (m.imports!==0||m.memory!==0||m.start!==false) return 'HOLD-non-scalar-environment';
  if (!eq(m.sections,[1,3,7,10])) return 'HOLD-current-emitter-section-topology';
  const n=c.functions.length;
  if (!list(m.types)||m.types.length!==n) return 'HOLD-current-type-table-count';
  if (!list(m.functionTypes)||m.functionTypes.length!==n||m.codeBodyCount!==n)
    return 'HOLD-definition-count';
  for(let i=0;i<n;i++){
    const t=m.types[i], arity=c.functions[i][1];
    if(!t||!eq(t.params,Array(arity).fill('i32'))||!eq(t.results,['i32']))
      return 'HOLD-type-shape';
    const ti=m.functionTypes[i];
    if(!isIndex(ti,m.types.length)) return 'HOLD-type-index';
  }
  if(!list(m.exports)||m.exports.length!==c.exportNames.length) return 'HOLD-export-count';
  for(let i=0;i<c.exportNames.length;i++){
    const e=m.exports[i],name=c.exportNames[i],definition=c.functions.findIndex(f=>f[0]===name);
    if(!e||e.name!==name||e.kind!=='function') return 'HOLD-export-name-kind-order';
    if(!isIndex(e.index,n)||e.index!==definition) return 'HOLD-export-definition-join';
    const t=m.types[m.functionTypes[e.index]],arity=c.functions[definition][1];
    if(!t||!eq(t.params,Array(arity).fill('i32'))||!eq(t.results,['i32']))
      return 'HOLD-export-type-join';
  }
  // Current source emits one type per declaration in its registration order.
  // This is an exact artifact-family witness, not a general valid Wasm rule.
  for(let i=0;i<n;i++)if(m.functionTypes[i]!==i)return 'HOLD-function-type-order';
  return 'MATCH-metadata-contract-only';
}
function signedLines(xs){
  if(!Array.isArray(xs))return null;
  for(let i=0;i<xs.length;i++)if(!Object.hasOwn(xs,i)||!Number.isInteger(xs[i])||xs[i]<-2147483648||xs[i]>2147483647)return null;
  return xs.map(x=>String(x)).join('\n')+'\n';
}
const output=[];
function check(name,fixture,mutate,want) {
  const c=contracts[fixture], m=expectedMetadata(c);
  mutate(m);
  const got=witness(c,m);
  if(got!==want) throw Error(name+': '+got+' expected '+want);
  output.push({name,fixture,want,got});
}
for(const f of Object.keys(contracts))check('exact-frozen-fixture-shape',f,()=>{},'MATCH-metadata-contract-only');
const cases=[
 ['standard-validation-unknown','frost',m=>m.standardValidation='unknown','HOLD-independent-validation'],
 ['standard-validation-false','frost',m=>m.standardValidation='stipulated-no','HOLD-independent-validation'],
 ['other-profile','frost',m=>m.profile='other','HOLD-profile'],
 ['imports','frost',m=>m.imports=1,'HOLD-non-scalar-environment'],
 ['memory','frost',m=>m.memory=1,'HOLD-non-scalar-environment'],
 ['start','frost',m=>m.start=true,'HOLD-non-scalar-environment'],
 ['import-section','frost',m=>m.sections=[1,2,3,7,10],'HOLD-current-emitter-section-topology'],
 ['memory-section','frost',m=>m.sections=[1,3,5,7,10],'HOLD-current-emitter-section-topology'],
 ['start-section','frost',m=>m.sections=[1,3,7,8,10],'HOLD-current-emitter-section-topology'],
 ['table-section','frost',m=>m.sections=[1,3,4,7,10],'HOLD-current-emitter-section-topology'],
 ['custom-section','frost',m=>m.sections=[0,1,3,7,10],'HOLD-current-emitter-section-topology'],
 ['wrong-section-order','frost',m=>m.sections=[3,1,7,10],'HOLD-current-emitter-section-topology'],
 ['missing-section','frost',m=>m.sections=[1,7,10],'HOLD-current-emitter-section-topology'],
 ['duplicate-section','frost',m=>m.sections=[1,3,7,7,10],'HOLD-current-emitter-section-topology'],
 ['wrong-type-count','frost',m=>m.types.pop(),'HOLD-current-type-table-count'],
 ['wrong-param-count-in-range-type','frost',m=>m.types[0].params=['i32'],'HOLD-type-shape'],
 ['wrong-param-type','frost',m=>m.types[0].params=['i32','i64'],'HOLD-type-shape'],
 ['wrong-return-type','frost',m=>m.types[1].results=['i64'],'HOLD-type-shape'],
 ['missing-return','frost',m=>m.types[1].results=[],'HOLD-type-shape'],
 ['wrong-type-table-order','frost',m=>[m.types[0],m.types[1]]=[m.types[1],m.types[0]],'HOLD-type-shape'],
 ['missing-type-parameter-slot','frost',m=>delete m.types[0].params[0],'HOLD-type-shape'],
 ['missing-section-slot','frost',m=>delete m.sections[0],'HOLD-current-emitter-section-topology'],
 ['wrong-function-count','frost',m=>m.functionTypes.pop(),'HOLD-definition-count'],
 ['wrong-code-body-count','frost',m=>m.codeBodyCount--,'HOLD-definition-count'],
 ['negative-type-index','frost',m=>m.functionTypes[0]=-1,'HOLD-type-index'],
 ['out-of-range-type-index','frost',m=>m.functionTypes[0]=m.types.length,'HOLD-type-index'],
 ['in-range-wrong-arity-binding','frost',m=>m.functionTypes[0]=1,'HOLD-export-type-join'],
 ['same-arity-type-binding-order','scalar',m=>[m.functionTypes[1],m.functionTypes[2]]=[m.functionTypes[2],m.functionTypes[1]],'HOLD-function-type-order'],
 ['missing-export','frost',m=>m.exports.pop(),'HOLD-export-count'],
 ['extra-native-main','frost',m=>m.exports.push({name:'main',kind:'function',index:2}),'HOLD-export-count'],
 ['wrong-export-kind','frost',m=>m.exports[0].kind='memory','HOLD-export-name-kind-order'],
 ['reversed-export-order','frost',m=>m.exports.reverse(),'HOLD-export-name-kind-order'],
 ['duplicate-export-name','frost',m=>m.exports[1].name=m.exports[0].name,'HOLD-export-name-kind-order'],
 ['wrong-export-name','frost',m=>m.exports[0].name='Clear_frost','HOLD-export-name-kind-order'],
 ['negative-export-index','frost',m=>m.exports[0].index=-1,'HOLD-export-definition-join'],
 ['out-of-range-export-index','frost',m=>m.exports[0].index=m.functionTypes.length,'HOLD-export-definition-join'],
 ['wrong-export-arity-definition','frost',m=>m.exports[0].index=1,'HOLD-export-definition-join'],
 ['same-signature-wrong-export-definition','scalar',m=>m.exports[0].index=3,'HOLD-export-definition-join'],
 ['private-definition-export','scalar',m=>m.exports[1].index=1,'HOLD-export-definition-join']
];
for(const row of cases)check(...row);
const receiverTranscript=Object.entries(contracts).map(([name,c])=>({name,canonicalExpectedSigned:signedLines(c.expectedSigned),outputCount:c.expectedSigned.length}));
const transcriptControls=[
 {name:'signed-minimum',input:[-2147483648],want:'-2147483648\n'},
 {name:'signed-maximum',input:[2147483647],want:'2147483647\n'},
 {name:'signed-minus-one',input:[-1],want:'-1\n'},
 {name:'missing-result-slot',input:new Array(1),want:null},
 {name:'wrong-unsigned-text-domain',input:[4294967295],want:null},
 {name:'fraction-not-i32',input:[1.5],want:null},
 {name:'out-of-range-negative',input:[-2147483649],want:null},
 {name:'numeric-string-not-typed-i32',input:['1'],want:null}
].map(t=>{const got=signedLines(t.input);if(got!==t.want)throw Error('transcript '+t.name);return{...t,got};});
return {scope:'synthetic metadata and expected transcript formatting only; no actual standard runtime, emitted binary, or host/loader verification',contracts,controls:output,counts:{positive:2,negative:cases.length,transcript:transcriptControls.length},receiverTranscript,transcriptControls};
```

## Exact model result serialization
UTF-8 9440 bytes, SHA-256 38fc3fbf52318bea74508e6a131ffebb0d6cf81090055d650df78d0f21344cd8. Replay with JSON.stringify(result,null,2), without terminal LF.
```json
{
  "scope": "synthetic metadata and expected transcript formatting only; no actual standard runtime, emitted binary, or host/loader verification",
  "contracts": {
    "frost": {
      "functions": [
        [
          "clear_frost",
          2
        ],
        [
          "frost_unlocked",
          1
        ],
        [
          "main",
          0
        ]
      ],
      "exportNames": [
        "clear_frost",
        "frost_unlocked"
      ],
      "expectedSigned": [
        59,
        0,
        20,
        0,
        60,
        1,
        21,
        0,
        100,
        1,
        21,
        0,
        0,
        0
      ]
    },
    "scalar": {
      "functions": [
        [
          "logic",
          2
        ],
        [
          "bounded_truth",
          1
        ],
        [
          "sum",
          1
        ],
        [
          "arithmetic",
          2
        ],
        [
          "main",
          0
        ]
      ],
      "exportNames": [
        "logic",
        "arithmetic"
      ],
      "expectedSigned": [
        2,
        1,
        0,
        2,
        -2147483648,
        1,
        1,
        1,
        5,
        2,
        12,
        -12,
        -2147483648
      ]
    }
  },
  "controls": [
    {
      "name": "exact-frozen-fixture-shape",
      "fixture": "frost",
      "want": "MATCH-metadata-contract-only",
      "got": "MATCH-metadata-contract-only"
    },
    {
      "name": "exact-frozen-fixture-shape",
      "fixture": "scalar",
      "want": "MATCH-metadata-contract-only",
      "got": "MATCH-metadata-contract-only"
    },
    {
      "name": "standard-validation-unknown",
      "fixture": "frost",
      "want": "HOLD-independent-validation",
      "got": "HOLD-independent-validation"
    },
    {
      "name": "standard-validation-false",
      "fixture": "frost",
      "want": "HOLD-independent-validation",
      "got": "HOLD-independent-validation"
    },
    {
      "name": "other-profile",
      "fixture": "frost",
      "want": "HOLD-profile",
      "got": "HOLD-profile"
    },
    {
      "name": "imports",
      "fixture": "frost",
      "want": "HOLD-non-scalar-environment",
      "got": "HOLD-non-scalar-environment"
    },
    {
      "name": "memory",
      "fixture": "frost",
      "want": "HOLD-non-scalar-environment",
      "got": "HOLD-non-scalar-environment"
    },
    {
      "name": "start",
      "fixture": "frost",
      "want": "HOLD-non-scalar-environment",
      "got": "HOLD-non-scalar-environment"
    },
    {
      "name": "import-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "memory-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "start-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "table-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "custom-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "wrong-section-order",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "missing-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "duplicate-section",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "wrong-type-count",
      "fixture": "frost",
      "want": "HOLD-current-type-table-count",
      "got": "HOLD-current-type-table-count"
    },
    {
      "name": "wrong-param-count-in-range-type",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "wrong-param-type",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "wrong-return-type",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "missing-return",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "wrong-type-table-order",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "missing-type-parameter-slot",
      "fixture": "frost",
      "want": "HOLD-type-shape",
      "got": "HOLD-type-shape"
    },
    {
      "name": "missing-section-slot",
      "fixture": "frost",
      "want": "HOLD-current-emitter-section-topology",
      "got": "HOLD-current-emitter-section-topology"
    },
    {
      "name": "wrong-function-count",
      "fixture": "frost",
      "want": "HOLD-definition-count",
      "got": "HOLD-definition-count"
    },
    {
      "name": "wrong-code-body-count",
      "fixture": "frost",
      "want": "HOLD-definition-count",
      "got": "HOLD-definition-count"
    },
    {
      "name": "negative-type-index",
      "fixture": "frost",
      "want": "HOLD-type-index",
      "got": "HOLD-type-index"
    },
    {
      "name": "out-of-range-type-index",
      "fixture": "frost",
      "want": "HOLD-type-index",
      "got": "HOLD-type-index"
    },
    {
      "name": "in-range-wrong-arity-binding",
      "fixture": "frost",
      "want": "HOLD-export-type-join",
      "got": "HOLD-export-type-join"
    },
    {
      "name": "same-arity-type-binding-order",
      "fixture": "scalar",
      "want": "HOLD-function-type-order",
      "got": "HOLD-function-type-order"
    },
    {
      "name": "missing-export",
      "fixture": "frost",
      "want": "HOLD-export-count",
      "got": "HOLD-export-count"
    },
    {
      "name": "extra-native-main",
      "fixture": "frost",
      "want": "HOLD-export-count",
      "got": "HOLD-export-count"
    },
    {
      "name": "wrong-export-kind",
      "fixture": "frost",
      "want": "HOLD-export-name-kind-order",
      "got": "HOLD-export-name-kind-order"
    },
    {
      "name": "reversed-export-order",
      "fixture": "frost",
      "want": "HOLD-export-name-kind-order",
      "got": "HOLD-export-name-kind-order"
    },
    {
      "name": "duplicate-export-name",
      "fixture": "frost",
      "want": "HOLD-export-name-kind-order",
      "got": "HOLD-export-name-kind-order"
    },
    {
      "name": "wrong-export-name",
      "fixture": "frost",
      "want": "HOLD-export-name-kind-order",
      "got": "HOLD-export-name-kind-order"
    },
    {
      "name": "negative-export-index",
      "fixture": "frost",
      "want": "HOLD-export-definition-join",
      "got": "HOLD-export-definition-join"
    },
    {
      "name": "out-of-range-export-index",
      "fixture": "frost",
      "want": "HOLD-export-definition-join",
      "got": "HOLD-export-definition-join"
    },
    {
      "name": "wrong-export-arity-definition",
      "fixture": "frost",
      "want": "HOLD-export-definition-join",
      "got": "HOLD-export-definition-join"
    },
    {
      "name": "same-signature-wrong-export-definition",
      "fixture": "scalar",
      "want": "HOLD-export-definition-join",
      "got": "HOLD-export-definition-join"
    },
    {
      "name": "private-definition-export",
      "fixture": "scalar",
      "want": "HOLD-export-definition-join",
      "got": "HOLD-export-definition-join"
    }
  ],
  "counts": {
    "positive": 2,
    "negative": 39,
    "transcript": 8
  },
  "receiverTranscript": [
    {
      "name": "frost",
      "canonicalExpectedSigned": "59\n0\n20\n0\n60\n1\n21\n0\n100\n1\n21\n0\n0\n0\n",
      "outputCount": 14
    },
    {
      "name": "scalar",
      "canonicalExpectedSigned": "2\n1\n0\n2\n-2147483648\n1\n1\n1\n5\n2\n12\n-12\n-2147483648\n",
      "outputCount": 13
    }
  ],
  "transcriptControls": [
    {
      "name": "signed-minimum",
      "input": [
        -2147483648
      ],
      "want": "-2147483648\n",
      "got": "-2147483648\n"
    },
    {
      "name": "signed-maximum",
      "input": [
        2147483647
      ],
      "want": "2147483647\n",
      "got": "2147483647\n"
    },
    {
      "name": "signed-minus-one",
      "input": [
        -1
      ],
      "want": "-1\n",
      "got": "-1\n"
    },
    {
      "name": "missing-result-slot",
      "input": [
        null
      ],
      "want": null,
      "got": null
    },
    {
      "name": "wrong-unsigned-text-domain",
      "input": [
        4294967295
      ],
      "want": null,
      "got": null
    },
    {
      "name": "fraction-not-i32",
      "input": [
        1.5
      ],
      "want": null,
      "got": null
    },
    {
      "name": "out-of-range-negative",
      "input": [
        -2147483649
      ],
      "want": null,
      "got": null
    },
    {
      "name": "numeric-string-not-typed-i32",
      "input": [
        "1"
      ],
      "want": null,
      "got": null
    }
  ]
}
```
