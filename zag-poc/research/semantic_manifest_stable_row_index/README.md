# Archimedes / Sylor research receipt: stable raw-name row index for current semantic manifest matching

Status: **inert mathematical/source research; HOLD all native activation, authority changes, and performance claims.** No actual semantic manifest record was created, read from a user checkout, changed, published, or presented to a real compiler. The source was read at the pinned public repository commit. The model is a pure in-tool synthetic JavaScript/BigInt algorithm comparison; no terminal, native compiler, repository write, strict-gate workaround, network service invocation beyond the read-only origin source lookup, or measurement of wall time. This is distinct from ratio keys, decimal carry, switch classification, and adaptive binary layout research. It is aimed at making the existing compiler do less repeated record traversal, including when it compiles itself.

## Exact public source identity

Repository Sylorlabs/Sylor, research branch codex/sylor-2027 observed at commit `cb580dccd0b1c27d11b658d5f20025b9a23624f7`, tree `6d131f6a50b50ce30ee9bfe6da8f05e77f9f459e`, sole parent `a212efbacae6e863a54f2c0898cdc5148fbb330b`. Actual recursive tree had 4,143 entries, untruncated. The prior research inventory contained no matching row-index direction. This is a new proposed technique, not a replacement for previous accepted evidence. Main/default untouched.

| Exact path | Bytes | Git blob SHA-1 | Raw SHA-256 |
|---|---:|---|---|
| zag-poc/selfhost/semantic_manifest.syl | 45247 | c592dd3dd4b90b64f82668470c753d09da7c2fd3 | 693129015b09efbe793676194331cda781b9b5ac1b52a67cd68924db0fab8f46 |
| zag-poc/selfhost/semantic_manifest_format.syl | 19223 | fb6517bf35db600c10e86d2c5dc3675a114b3429 | ecc93d8bc899970bb5f9ecb4c0c9168eacfde9b069d22dee330bae9bdf5eac5a |
| zag-poc/selfhost/zagd.syl | 25507 | 9ba871b351a7324f38da72315c511b63e1c2e0d6 | 3a31f7769a89ab5935028a1a7c1aee294389689cd460e352a41378f5b2b53f2c |
| zag-poc/selfhost/native/znc.syl | 468751 | 790dce7459d2764ae3909925b01fca01c733396b | 78e8c810a3589bf10594e5bdd0970f3662f5fea22c740ff9813c92406e1d8bef |
| zag-poc/selfhost/package_resolve.syl | 59993 | d3c470f577b00f7ffab1387fa720fc66da5f79ba | 6dfe9cb311e4cdafd99f8c7ea515fdaa9f714fb2218441f522243066ff0d3142 |
| zag-poc/selfhost/native/foreground_cache.syl | 18443 | a20299987441b8fbe2caa6bcc36d03cb53acd60b | 77428d5fc8af3f4ba1f8b33569956d3e61050648fdf43339f4ecdf2e7073dec2 |

## Actual ordinary compiler work and authority boundary

Read semantic_manifest.syl lines 510–555: semantic_manifest_matches_unit_inputs decodes the exact record, requires valid=1, graph_complete=1 and actual root-source equality, scans every line to count module_node rows, rejects mismatched count, then visits resolved modules in their original order. For each, it invokes the same sm_project_graph_path, hashes the actual source, and calls semantic_manifest_module_match_count. This latter routine scans the *entire identical text* once per module, splitting LF including the final line. Only rows with byte length > 12 and exact twelve-byte module_node= prefix count. The first tab separates name from raw hash suffix; rows without a tab still contribute to the initial count but not to per-module matches. For an exact name match only, it computes smf_hash and compares with zagd_hash_equal. It counts all exact matching row occurrences and accepts a given module only at count one, freeing each projected path exactly as now. It does not choose a first row or deduplicate. The producer at lines 477–484 uses the same projection and source hash. The projection and corresponding release function at lines 336–392 are lexical and include special root labels, relative/project-contained paths, an exact project boundary, external absolute paths, and absent-root/cwd behavior; no replacement projection is proposed.

Actual semantic_manifest_format.syl lines 15–20 retains the original header/advisory/no-executable-authority/complete flags, checksum boundary and all root/identity checks. The initial decoder does not independently parse every module row. smf_uint gives -1 for empty or nondigit input; arithmetic has no explicit overflow guard. smf_part obtains its requested comma field; first three fields supply the original hash, other fields are not newly interpreted. The actual parser is not replaced, hardened, relaxed, or used as a new validation authority. Matching potentially overflowing numeric input is explicitly outside the model's established result domain; it must take the unchanged legacy validation path in a future implementation. No wraparound, trap, rejection, or acceptance result assumed for this domain. A modeled overflow marker means HOLD, not a new semantic result.

Actual zagd.syl lines 231–260 uses two deterministic modular cache-identity rolling hashes plus byte count, and explicitly says these are not cryptographic authenticity primitives. Retain the entire existing hash function and equality, no substitute hash or collision assumption. The real cache reader and key remain untouched: native/znc.syl 6440–6457, 6467–6486, 7766–7778 (also 2657). The compiler determines actual cwd and projects the exact current unit. The machine-cache consumer requires prior publication and bounded regular record read, decodes again, requires exact match, then uses existing graph identity. The separate profile path reads/validates current compilation before examining a plan. The native/foreground_cache.syl line 32 key equality binds all original compiler, version, root, label, content, dependencies, graph, target, ABI and policy hash fields; read controls line 91 onwards are unchanged. No sharing between distinct reads, cache hit and miss, projects, epochs, or consumers. The actual ordinary compiler and profile cache depend on this validation, which is why candidate admission/ownership and all independent gates must be held unchanged. The experiment does not test or assert real cache admission, cache trust, executable identity, malformed packet acceptance, or development/distribution authority. It creates no actual record, checksum, cached executable or profile plan.

## Proposed narrow future shared-work mechanism

1. Leave the exact old decoder, root hash, graph completeness, initial LF/prefix row count and mismatch early exit intact. In addition to those existing checks, admit only for research an immutable borrowed text owner whose lifetime and read identity remain provable through the entire call. Exact tentative cap 8,388,608 text bytes and 8,192 resolved modules (a candidate eligibility restriction, not a new general validation limit); ensure every array size, record count, scratch index and sort step fits its intended integer representation. Unknown state goes to the unchanged whole legacy function. This research does not assert that the required allocation recovery/owner API currently exists.
2. One further complete pass locates each qualifying line and its original first tab. Store borrowed raw name and raw suffix slices and original ordinal only, never preparse unmatched hashes. Keep count from the unchanged first pass; do not discard a count-contributing line merely because it lacks a tab.
3. Stable bottom-up merge-sort that short index by exact unsigned byte lexicographic comparison (existing package_resolve.syl 483–495 comparator is the source witness, not a preapproved new import or actual implementation). Equal names preserve encounter order; no normalization, interning, hash-table collision shortcut or locale sorting. Locate lower/upper exact-name bounds per original module using that comparator. The resulting bucket must equal the subsequence that old scan would visit, in exactly the same order. Reuse the actual original projection/hash/free of each module and the actual same smf_hash and zagd_hash_equal on its matched raw suffixes only; count every exact matching occurrence and retain original first rejection.
4. A future active narrow admission may conservatively hold duplicate/ambiguous ownership, invalid slice/scratch state, unknown numeric behavior or other uncertain cases and use the whole original validation. This model demonstrates observation/order equivalence for bounded duplicate matching, **not** a stronger application or cache invariant. No collapse of same-name/different-hash rows, no change to old count semantics or malformed legacy interpretation, no new acceptance or rejection policy. Do not expose index/name ordinal as an authority, cache key, public evidence, provider access or ABI. No persisted index or cross-read sharing.
5. Any failed/uncertain allocation, owner mutation/alias/lifetime, unchecked bounds, or unsupported numeric behavior selects unchanged legacy validation. Temporary index and sort scratch must be disposed on all exits through existing verified ownership primitives. A candidate cannot claim correct recovery if native allocator fail behavior is unknown. In particular, before any potentially overflowing matching field can enter a new parser path, use only a proven bound for that old call or fallback; the bound is not an alternate interpretation of the hash. Existing reads, checksums, root/module projection order, content hashing, free order, result and independent gates are not bypassed.

Proof on the bounded, known data domain: after unchanged count gate, let R be the ordered list of prefix rows with a first tab. For a projected name n, the original scans all text then visits exactly the subsequence Q of R having name byte-equal to n. Strict total byte order puts those equal names in a contiguous interval; stable sorting preserves every original relative order and occurrence. Equal lower/upper bounds locate exactly Q, including empty Q. Therefore the old exact parser/hash-equality invocations, in original order, produce the same count for each module under deterministic original bounded parsing and unchanged immutable owner. Induct on the original module-query loop: same projected name and source hash, same count and exact early stopping, hence same Boolean result in this domain. The graph/source decoder step is not reimplemented by this proof; it is stipulated unchanged. Duplicate names can keep worst-case quadratic bucket visits. Invalid/corrupted parser states, overflowing arithmetic, concurrent mutation, allocation failure and effect ordering outside these established premises are held and require original route/native proof. No guarantee of existing correctness outside this premise is asserted.

Work model: for N resolved modules and M text bytes, the original accepted path visits (N+1)(M+1) byte-loop positions for node count and repeated row matcher, plus its exact existing parsing. The indexed path visits 2(M+1) such positions plus stable sorting and lower/upper byte-name comparisons and exact same selected-bucket parsing. Counting name comparisons is not counting the bytes inside comparisons or actual instructions. For ordinary unique rows, the common text traversals change from O(NM) to O(M + N log N name comparisons), ignoring unchanged source hash, decoder, path and allocation cost. With many duplicate names, long common prefixes or small N, savings can shrink or vanish. The index and scratch consume extra storage; no timing or total-instruction reduction claim. The model deliberately reports the observed legacy path only on policy/overflow fallback, not wasted preliminary candidate work; total fallback costs have not been measured. Native implementation should select small/unprofitable or unsupported cases conservatively and measure that full decision cost.

## Actual pure in-tool result

Executed the exact function body below once through the ordinary JavaScript orchestration tool, on benign authored synthetic text only. Seed 0x510f2a19, 27 directed cases, 512 generated cases, and five distinct accepted scale constructions; no compared result or parse-ordinal/count trace disagreement on bounded inputs. One directed matching overflow case is not a Boolean success: recorded legacy-only/held. Directed cases cover exact raw byte equality including canonically different Unicode spellings, first tab, no tab, terminal newline variants, root/source identity guard, malformed bounded fields, unchanged duplicate/count semantics and fallback. 183/329 generated model outputs true/false respectively are a synthetic distribution, **not** a real cache acceptance census. Valid UTF-8 strings only, no invalid-byte model, no native Unicode normalization. The production proposal requires raw byte slices, not UTF-16 indexing. Model's projection and rolling hash are synthetic bounded translations verified against cited source; native originals must remain exactly authoritative.

| Unique synthetic modules | Synthetic text bytes | Old full scans | New full scans | Old scanned byte-loop positions | New scanned byte-loop positions | Added sort / bound name comparisons | Same hash parses |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 845 | 2 | 2 | 1692 | 1692 | 0 / 2 | 1 |
| 8 | 6641 | 9 | 2 | 59778 | 13284 | 12 / 51 | 8 |
| 32 | 26667 | 33 | 2 | 880044 | 53336 | 80 / 323 | 32 |
| 128 | 107051 | 129 | 2 | 13809708 | 214104 | 448 / 1795 | 128 |
| 512 | 430763 | 513 | 2 | 220981932 | 861528 | 2304 / 9219 | 512 |

This is a complexity/work-count finding, not a native performance benchmark. At N=1 scan count is identical and indexed setup adds work. Descending fixture records are interleaved with eight unrelated fact lines per module; not real compiler data, not representative timing. Name-comparison/scan counts do not include allocation, record decode/checksum, source hashing, projection, reading or other compiler work; keep those unchanged and account for elapsed full validation before any promotion.

## Required next real evidence (currently HOLD)

- Independent replay of exact model and citations, source ownership/allocator and native arithmetic review. No automatic activation from this receipt. Prior strict research-inventory/purity gate unresolved; do not alter/exclude its inputs, rebuild from an unauthorized projection, or bypass permission/cleanup boundaries.
- When genuine authorized native reproducibility and existing strict compiler self-host gates are available, use one exact opt-in candidate against unchanged old path on ordinary authored fixtures, no actual cache or provider/private records. Retain all original semantic_manifest_test.syl, semantic_manifest_publish_test.syl and native/foreground_cache_test.syl controls (tree pins c5d1ae5a5c7de6b99a3c808350bf725faa8de253, 301031985422875d95460f88441ee744a650d86e, 5d832e27d5319a52aebf099b920665f1edf651e3). Include synthetic unique/duplicate ordered and malformed rows, no-tab, leading/trailing, raw bytes/prefix/first-tab, owner and bounded scratch/fallback, root/cwd/external/special paths, original numeric behavior, and actual old result/error/order equivalence. Any parser overflow remains legacy-only unless independently proven by existing strict semantics. No altered gate, cache key, read safety, authority, graph identity or miss/rebuild path.
- Only then measure old/new same actual compiler binary/profile ordinary full validation and whole compile (including compiling compiler), protected hit/miss and profile-disabled controls, backend output identity, and every existing native gate with its exact real configured deadlines; no assumed deadline from this model. Measure small module counts, long names/common prefixes, duplicate/held/overflow/owner/fallback, and realistic increasing graph/record sizes. Record scratch bytes and allocations; include independent repeated clean matched optimized C17/C++20 old and same stable index plan on identical bytes, projections, source hashes, count/refusal, lifetimes and error behavior. Do not compare an optimized Sylor index against a deliberately inferior C/C++ implementation only. Preserve whole-language performance and efficiency ordering, require protected semantic regressions absent, independent actual native speed and memory evidence and strict self-host/fixpoint before any default discussion. Native toolchain/SDK and repository are untouched.

## Exact model function body
UTF-8 bytes 10967; SHA-256 8c3948a43da3c25cb1f49839304ff69c270ea4fd9ffa96e6120c76fb7c541139. Reproduce as `const result = new Function(body)();` using the exact bytes between the following fence lines (no terminal newline in body).

```javascript
// Pure bounded mathematical row-index model, no actual cache or compiler record.
const MAX=9223372036854775807n;
function utf8(s){const out=[];for(const ch of s){const c=ch.codePointAt(0);if(c<128)out.push(c);else if(c<2048)out.push(192|(c>>6),128|(c&63));else if(c<65536)out.push(224|(c>>12),128|((c>>6)&63),128|(c&63));else out.push(240|(c>>18),128|((c>>12)&63),128|((c>>6)&63),128|(c&63));}return out;}
function byteCompare(a,b){const x=utf8(a),y=utf8(b),n=Math.min(x.length,y.length);for(let i=0;i<n;i++){if(x[i]<y[i])return -1;if(x[i]>y[i])return 1;}return x.length<y.length?-1:x.length>y.length?1:0;}
function contentHash(s){let a=216613626n,b=131542391n;const bytes=utf8(s);for(const c of bytes){a=(a*257n+BigInt(c)+1n)%1000000007n;b=(b*263n+BigInt(c)+1n)%1000000009n;}return [a,b,BigInt(bytes.length)];}
const eqHash=(a,b)=>a.every((x,i)=>x===b[i]);
function parseUInt(s){if(s.length===0)return -1n;let n=0n;for(const c of s){if(c<'0'||c>'9')return -1n;n=n*10n+BigInt(c);if(n>MAX)return null;}return n;}
function parseHashBounded(s){const parts=s.split(',');const v=[];for(let i=0;i<3;i++){const n=parseUInt(parts[i]??'');if(n===null)return null;v.push(n);}return v;}
function absolute(base,path){if(!base||!path)return path;const combined=path[0]==='/'?path:base+'/'+path;const parts=[];for(const p of combined.split('/')){if(!p||p==='.')continue;if(p==='..'){if(parts.length)parts.pop();}else parts.push(p);}return (combined[0]==='/'?'/':'')+parts.join('/');}
function project(moduleName,raw,cwd,root){if(raw==='<root>')return moduleName;if(!cwd||!root)return raw;const a=absolute(cwd,raw),r=absolute(cwd,root);const inProject=r.length>0&&(a===r||(r==='/'?a.length>1&&a[0]==='/':a.length>r.length&&a.startsWith(r)&&r[r.length-1]!=='/'&&a[r.length]==='/'));return a.length>r.length&&inProject?a.slice(r==='/'?1:r.length+1):a;}
function stats(){return {fullScans:0,textByteLoopVisits:0,prefixRows:0,firstTabSearches:0,hashParses:0,sortNameComparisons:0,boundNameComparisons:0,bucketRowVisits:0};}
function scan(text,s,each){s.fullScans++;s.textByteLoopVisits+=utf8(text).length+1;let lineIndex=0;for(const line of text.split('\n')){if(line.length>12&&line.startsWith('module_node=')){s.prefixRows++;each(line.slice(12),lineIndex);}lineIndex++;}}
function countRows(text,s){let n=0;scan(text,s,()=>n++);return n;}
function rowParts(text,ordinal,s){s.firstTabSearches++;const tab=text.indexOf('\t');if(tab<0)return null;return {name:text.slice(0,tab),suffix:text.slice(tab+1),ordinal};}
function preGate(f){return f.valid&&f.complete&&eqHash(f.claimedRoot,contentHash(f.rootSource));}
function wanted(f,m){return {name:project(f.moduleName,m.raw,f.cwd,f.root),hash:contentHash(m.source)};}
function finalize(q,trace,s,path){return{result:q,trace,stats:s,path};}
function legacy(f){
 const s=stats(),trace=[];
 if(!preGate(f))return finalize(false,trace,s,'legacy');
 if(countRows(f.text,s)!==f.modules.length)return finalize(false,trace,s,'legacy');
 for(const m of f.modules){const q=wanted(f,m);let count=0,unknown=false;const parsed=[];
  scan(f.text,s,(node,ordinal)=>{const r=rowParts(node,ordinal,s);if(!r||r.name!==q.name)return;s.hashParses++;parsed.push(r.ordinal);const got=parseHashBounded(r.suffix);if(got===null){unknown=true;return;}if(eqHash(got,q.hash))count++;});
  trace.push({name:q.name,parsed,count,unknown});
  if(unknown)return finalize('legacy-only-oversize-hash-model',trace,s,'legacy');
  if(count!==1)return finalize(false,trace,s,'legacy');
 }
 return finalize(true,trace,s,'legacy');
}
function mergeSort(rows,s){
 let a=rows.slice(),b=new Array(a.length);
 for(let w=1;w<a.length;w*=2){for(let i=0;i<a.length;i+=2*w){let l=i,r=Math.min(i+w,a.length),endL=r,endR=Math.min(i+2*w,a.length),k=i;while(l<endL&&r<endR){s.sortNameComparisons++;if(byteCompare(a[l].name,a[r].name)<=0)b[k++]=a[l++];else b[k++]=a[r++];}while(l<endL)b[k++]=a[l++];while(r<endR)b[k++]=a[r++];}const t=a;a=b;b=t;}return a;
}
function bound(rows,name,upper,s){let lo=0,hi=rows.length;while(lo<hi){const m=lo+Math.floor((hi-lo)/2);s.boundNameComparisons++;const c=byteCompare(rows[m].name,name);if(c<0||(upper&&c===0))lo=m+1;else hi=m;}return lo;}
function indexed(f){
 const s=stats(),trace=[];
 if(!preGate(f))return finalize(false,trace,s,'index');
 if(countRows(f.text,s)!==f.modules.length)return finalize(false,trace,s,'index');
 // Isolated numeric storage/owner eligibility only; no new acceptance.
 if(!f.owner||!f.alloc||!f.indexArithmetic||f.modules.length>8192||utf8(f.text).length>8388608){const r=legacy(f);r.path='legacy-fallback';return r;}
 const rows=[];
 scan(f.text,s,(node,ordinal)=>{const r=rowParts(node,ordinal,s);if(r)rows.push(r);});
 const ordered=mergeSort(rows,s);
 for(const m of f.modules){const q=wanted(f,m),lo=bound(ordered,q.name,false,s),hi=bound(ordered,q.name,true,s),parsed=[];let count=0,unknown=false;
  for(let i=lo;i<hi;i++){const r=ordered[i];if(r.name!==q.name)throw Error('wrong exact bucket');s.bucketRowVisits++;s.hashParses++;parsed.push(r.ordinal);const got=parseHashBounded(r.suffix);if(got===null){unknown=true;continue;}if(eqHash(got,q.hash))count++;}
  trace.push({name:q.name,parsed,count,unknown});
  if(unknown){const old=legacy(f);old.path='legacy-fallback-oversize-hash-model';return old;}
  if(count!==1)return finalize(false,trace,s,'index');
 }
 return finalize(true,trace,s,'index');
}
const rootSource='synthetic root source',moduleName='src/main.syl',cwd='/lab/project',root='/lab/project';
function make(text,modules,extra={}){return{valid:true,complete:true,claimedRoot:contentHash(rootSource),rootSource,moduleName,cwd,root,owner:true,alloc:true,indexArithmetic:true,text,modules,...extra};}
const mod=(raw,source)=>({raw,source});
const row=(name,source)=>'module_node='+name+'\t'+contentHash(source).join(',');
const names=[mod('<root>','r'),mod('./src/../lib/a.syl','a'),mod('/other/lib.syl','outside'),mod('lib/café.syl','unicode')];
const basic=[row('/other/lib.syl','outside'),row('lib/café.syl','unicode'),'unrelated=fact',row('src/main.syl','r'),row('lib/a.syl','a'),''].join('\n');
const a=mod('lib/a.syl','a'),b=mod('lib/b.syl','b'),same=mod('./lib/../lib/a.syl','a'),a2=mod('./lib/a.syl','b'),empty=mod('','e');
const hh=contentHash('a').map(x=>x.toString());
const fixtures=[
 ['projected-root-relative-external-utf8',make(basic,names)],
 ['empty-zero-count',make('unrelated=abc\n',[])],
 ['line-prefix-and-empty-ignored',make(['module_node=',' prefixmodule_node=bad','other=module_node=x',row('lib/a.syl','a')].join('\n'),[a])],
 ['count-mismatch',make(row('lib/a.syl','a')+'\n'+row('lib/b.syl','b')+'\n',[a])],
 ['missing-tab-counted-not-matched',make('module_node=lib/a.syl\n',[a])],
 ['wrong-hash',make(row('lib/a.syl','b')+'\n',[a])],
 ['same-name-duplicate-identical',make([row('lib/a.syl','a'),row('lib/a.syl','a')].join('\n'),[a,b])],
 ['same-name-duplicate-different',make([row('lib/a.syl','b'),row('lib/a.syl','a')].join('\n'),[a,a2])],
 ['same-projected-name-repeat',make([row('lib/a.syl','a'),row('lib/b.syl','b')].join('\n'),[a,same])],
 ['unmatched-malformed-hash-not-parsed',make([row('lib/a.syl','a'),'module_node=unmatched\tbad,',''].join('\n'),[a,b])],
 ['matching-malformed-hash',make('module_node=lib/a.syl\tbad,1,2\n',[a])],
 ['matching-empty-hash',make('module_node=lib/a.syl\t\n',[a])],
 ['legacy-leading-zero-extra-field',make('module_node=lib/a.syl\t0'+hh[0]+','+hh[1]+','+hh[2]+',unused\n',[a])],
 ['first-tab-logic',make('module_node=lib/a.syl\t'+hh[0]+'\t,2,3\n',[a])],
 ['empty-name-raw',make(row('','e')+'\n',[empty])],
 ['case-exact',make(row('Lib/a.syl','a')+'\n',[a])],
 ['byte-exact-non-normalized',make(row('lib/cafe\u0301.syl','unicode')+'\n',[mod('lib/café.syl','unicode')])],
 ['blank-root-no-projection',make(row('./lib/a.syl','a'),[mod('./lib/a.syl','a')],{root:''})],
 ['root-slash-relative',make(row('lib/a.syl','a'),[mod('/lib/a.syl','a')],{root:'/'})],
 ['gate-invalid-view',make(basic,names,{valid:false})],
 ['gate-incomplete-graph',make(basic,names,{complete:false})],
 ['gate-root-mismatch',make(basic,names,{claimedRoot:contentHash('other')})],
 ['owner-uncertain-fallback',make(basic,names,{owner:false})],
 ['allocation-unavailable-fallback',make(basic,names,{alloc:false})],
 ['index-bound-arithmetic-fallback',make(basic,names,{indexArithmetic:false})],
 ['matching-hash-overflow-hold',make('module_node=lib/a.syl\t9223372036854775808,1,2\n',[a])],
 ['unmatched-hash-overflow-no-parse',make([row('lib/a.syl','a'),'module_node=unmatched\t9223372036854775808,1,2'].join('\n'),[a,b])]
];
function compareFixture(label,f){
 const x=legacy(f),y=indexed(f);
 if(x.result!==y.result||JSON.stringify(x.trace)!==JSON.stringify(y.trace))throw Error('difference '+label);
 return{name:label,result:x.result,path:y.path,queries:x.trace.length,parsedOrdinals:x.trace.map(q=>q.parsed),counts:x.trace.map(q=>q.count),oldScans:x.stats.fullScans,newScans:y.stats.fullScans,oldHashParses:x.stats.hashParses,newHashParses:y.stats.hashParses};
}
const directed=fixtures.map(([label,f])=>compareFixture(label,f));
let seed=0x510f2a19;
function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0;}
const randomSummary={fixtures:0,mismatches:0,accept:0,reject:0};
for(let k=0;k<512;k++){
 const n=1+rnd()%16,mods=[],lines=[];
 for(let i=0;i<n;i++){const raw='lib/'+(rnd()%Math.max(1,n-2))+'.syl',source='value-'+rnd()%12;mods.push(mod(raw,source));lines.push(row(project(moduleName,raw,cwd,root),source));if(rnd()%3===0)lines.push('fact=synthetic');}
 const change=rnd()%5,index=rnd()%lines.length;
 if(change===1)lines[index]='module_node=absent\t1,2,3';else if(change===2)lines[index]='module_node=missing-tab';else if(change===3)lines[index]='module_node=';
 const f=make(lines.join('\n')+(rnd()%2?'\n':''),mods),x=legacy(f),y=indexed(f);
 randomSummary.fixtures++;if(x.result===true)randomSummary.accept++;else randomSummary.reject++;
 if(x.result!==y.result||JSON.stringify(x.trace)!==JSON.stringify(y.trace))randomSummary.mismatches++;
}
const scale=[];
for(const n of [1,8,32,128,512]){
 const mods=[],lines=['unrelated=header'];
 for(let i=0;i<n;i++){const name='lib/mod-'+String(i).padStart(4,'0')+'.syl',source='synthetic module '+i;mods.push(mod(name,source));}
 // Deliberately descending module-node order, interleaved with unrelated records.
 for(let i=n-1;i>=0;i--){const m=mods[i];lines.push(row(m.raw,m.source));for(let j=0;j<8;j++)lines.push('fact_fn=synthetic-label-'+i+'-'+j+'\teffect_free=1\tvalue='+('x'.repeat(48)));}
 const f=make(lines.join('\n')+'\n',mods),x=legacy(f),y=indexed(f);
 if(x.result!==true||y.result!==true||JSON.stringify(x.trace)!==JSON.stringify(y.trace))throw Error('scale mismatch');
 scale.push({modules:n,textBytes:utf8(f.text).length,old:x.stats,candidate:y.stats});
}
if(randomSummary.mismatches)throw Error('random mismatch');
return{scope:'synthetic row matching after stipulated unchanged decode/root gate; no actual records',seed:'0x510f2a19',directed,random:randomSummary,scale};
```

## Exact result object serialization
UTF-8 bytes 12316; SHA-256 2e06df158269db2363695ae10a0b2d59fa2bf486667fa2649920d5ae5076cfb2. Serialize with `JSON.stringify(result,null,2)`; no terminal newline in serialized object.

```json
{
  "scope": "synthetic row matching after stipulated unchanged decode/root gate; no actual records",
  "seed": "0x510f2a19",
  "directed": [
    {
      "name": "projected-root-relative-external-utf8",
      "result": true,
      "path": "index",
      "queries": 4,
      "parsedOrdinals": [
        [
          3
        ],
        [
          4
        ],
        [
          0
        ],
        [
          1
        ]
      ],
      "counts": [
        1,
        1,
        1,
        1
      ],
      "oldScans": 5,
      "newScans": 2,
      "oldHashParses": 4,
      "newHashParses": 4
    },
    {
      "name": "empty-zero-count",
      "result": true,
      "path": "index",
      "queries": 0,
      "parsedOrdinals": [],
      "counts": [],
      "oldScans": 1,
      "newScans": 2,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "line-prefix-and-empty-ignored",
      "result": true,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          3
        ]
      ],
      "counts": [
        1
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "count-mismatch",
      "result": false,
      "path": "index",
      "queries": 0,
      "parsedOrdinals": [],
      "counts": [],
      "oldScans": 1,
      "newScans": 1,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "missing-tab-counted-not-matched",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        []
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "wrong-hash",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "same-name-duplicate-identical",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0,
          1
        ]
      ],
      "counts": [
        2
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 2,
      "newHashParses": 2
    },
    {
      "name": "same-name-duplicate-different",
      "result": true,
      "path": "index",
      "queries": 2,
      "parsedOrdinals": [
        [
          0,
          1
        ],
        [
          0,
          1
        ]
      ],
      "counts": [
        1,
        1
      ],
      "oldScans": 3,
      "newScans": 2,
      "oldHashParses": 4,
      "newHashParses": 4
    },
    {
      "name": "same-projected-name-repeat",
      "result": true,
      "path": "index",
      "queries": 2,
      "parsedOrdinals": [
        [
          0
        ],
        [
          0
        ]
      ],
      "counts": [
        1,
        1
      ],
      "oldScans": 3,
      "newScans": 2,
      "oldHashParses": 2,
      "newHashParses": 2
    },
    {
      "name": "unmatched-malformed-hash-not-parsed",
      "result": false,
      "path": "index",
      "queries": 2,
      "parsedOrdinals": [
        [
          0
        ],
        []
      ],
      "counts": [
        1,
        0
      ],
      "oldScans": 3,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "matching-malformed-hash",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "matching-empty-hash",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "legacy-leading-zero-extra-field",
      "result": true,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        1
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "first-tab-logic",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "empty-name-raw",
      "result": true,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        1
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "case-exact",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        []
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "byte-exact-non-normalized",
      "result": false,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        []
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "blank-root-no-projection",
      "result": true,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        1
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "root-slash-relative",
      "result": true,
      "path": "index",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        1
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "gate-invalid-view",
      "result": false,
      "path": "index",
      "queries": 0,
      "parsedOrdinals": [],
      "counts": [],
      "oldScans": 0,
      "newScans": 0,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "gate-incomplete-graph",
      "result": false,
      "path": "index",
      "queries": 0,
      "parsedOrdinals": [],
      "counts": [],
      "oldScans": 0,
      "newScans": 0,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "gate-root-mismatch",
      "result": false,
      "path": "index",
      "queries": 0,
      "parsedOrdinals": [],
      "counts": [],
      "oldScans": 0,
      "newScans": 0,
      "oldHashParses": 0,
      "newHashParses": 0
    },
    {
      "name": "owner-uncertain-fallback",
      "result": true,
      "path": "legacy-fallback",
      "queries": 4,
      "parsedOrdinals": [
        [
          3
        ],
        [
          4
        ],
        [
          0
        ],
        [
          1
        ]
      ],
      "counts": [
        1,
        1,
        1,
        1
      ],
      "oldScans": 5,
      "newScans": 5,
      "oldHashParses": 4,
      "newHashParses": 4
    },
    {
      "name": "allocation-unavailable-fallback",
      "result": true,
      "path": "legacy-fallback",
      "queries": 4,
      "parsedOrdinals": [
        [
          3
        ],
        [
          4
        ],
        [
          0
        ],
        [
          1
        ]
      ],
      "counts": [
        1,
        1,
        1,
        1
      ],
      "oldScans": 5,
      "newScans": 5,
      "oldHashParses": 4,
      "newHashParses": 4
    },
    {
      "name": "index-bound-arithmetic-fallback",
      "result": true,
      "path": "legacy-fallback",
      "queries": 4,
      "parsedOrdinals": [
        [
          3
        ],
        [
          4
        ],
        [
          0
        ],
        [
          1
        ]
      ],
      "counts": [
        1,
        1,
        1,
        1
      ],
      "oldScans": 5,
      "newScans": 5,
      "oldHashParses": 4,
      "newHashParses": 4
    },
    {
      "name": "matching-hash-overflow-hold",
      "result": "legacy-only-oversize-hash-model",
      "path": "legacy-fallback-oversize-hash-model",
      "queries": 1,
      "parsedOrdinals": [
        [
          0
        ]
      ],
      "counts": [
        0
      ],
      "oldScans": 2,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    },
    {
      "name": "unmatched-hash-overflow-no-parse",
      "result": false,
      "path": "index",
      "queries": 2,
      "parsedOrdinals": [
        [
          0
        ],
        []
      ],
      "counts": [
        1,
        0
      ],
      "oldScans": 3,
      "newScans": 2,
      "oldHashParses": 1,
      "newHashParses": 1
    }
  ],
  "random": {
    "fixtures": 512,
    "mismatches": 0,
    "accept": 183,
    "reject": 329
  },
  "scale": [
    {
      "modules": 1,
      "textBytes": 845,
      "old": {
        "fullScans": 2,
        "textByteLoopVisits": 1692,
        "prefixRows": 2,
        "firstTabSearches": 1,
        "hashParses": 1,
        "sortNameComparisons": 0,
        "boundNameComparisons": 0,
        "bucketRowVisits": 0
      },
      "candidate": {
        "fullScans": 2,
        "textByteLoopVisits": 1692,
        "prefixRows": 2,
        "firstTabSearches": 1,
        "hashParses": 1,
        "sortNameComparisons": 0,
        "boundNameComparisons": 2,
        "bucketRowVisits": 1
      }
    },
    {
      "modules": 8,
      "textBytes": 6641,
      "old": {
        "fullScans": 9,
        "textByteLoopVisits": 59778,
        "prefixRows": 72,
        "firstTabSearches": 64,
        "hashParses": 8,
        "sortNameComparisons": 0,
        "boundNameComparisons": 0,
        "bucketRowVisits": 0
      },
      "candidate": {
        "fullScans": 2,
        "textByteLoopVisits": 13284,
        "prefixRows": 16,
        "firstTabSearches": 8,
        "hashParses": 8,
        "sortNameComparisons": 12,
        "boundNameComparisons": 51,
        "bucketRowVisits": 8
      }
    },
    {
      "modules": 32,
      "textBytes": 26667,
      "old": {
        "fullScans": 33,
        "textByteLoopVisits": 880044,
        "prefixRows": 1056,
        "firstTabSearches": 1024,
        "hashParses": 32,
        "sortNameComparisons": 0,
        "boundNameComparisons": 0,
        "bucketRowVisits": 0
      },
      "candidate": {
        "fullScans": 2,
        "textByteLoopVisits": 53336,
        "prefixRows": 64,
        "firstTabSearches": 32,
        "hashParses": 32,
        "sortNameComparisons": 80,
        "boundNameComparisons": 323,
        "bucketRowVisits": 32
      }
    },
    {
      "modules": 128,
      "textBytes": 107051,
      "old": {
        "fullScans": 129,
        "textByteLoopVisits": 13809708,
        "prefixRows": 16512,
        "firstTabSearches": 16384,
        "hashParses": 128,
        "sortNameComparisons": 0,
        "boundNameComparisons": 0,
        "bucketRowVisits": 0
      },
      "candidate": {
        "fullScans": 2,
        "textByteLoopVisits": 214104,
        "prefixRows": 256,
        "firstTabSearches": 128,
        "hashParses": 128,
        "sortNameComparisons": 448,
        "boundNameComparisons": 1795,
        "bucketRowVisits": 128
      }
    },
    {
      "modules": 512,
      "textBytes": 430763,
      "old": {
        "fullScans": 513,
        "textByteLoopVisits": 220981932,
        "prefixRows": 262656,
        "firstTabSearches": 262144,
        "hashParses": 512,
        "sortNameComparisons": 0,
        "boundNameComparisons": 0,
        "bucketRowVisits": 0
      },
      "candidate": {
        "fullScans": 2,
        "textByteLoopVisits": 861528,
        "prefixRows": 1024,
        "firstTabSearches": 512,
        "hashParses": 512,
        "sortNameComparisons": 2304,
        "boundNameComparisons": 9219,
        "bucketRowVisits": 512
      }
    }
  ]
}
```
