# Archimedes driver diagnostic composition census and decision
Source-only distinct research at 4fa81a8a118f1364981a0fd4bc7dff57d2783428; actual driver `zag-poc/selfhost/native/znc.syl` blob 790dce7459d2764ae3909925b01fca01c733396b. Native x86 backend a176bb7e925302a13c2841138d3615a11028f22e and ARM db54a49e5e47ffb817eb849e9faf27d185fb0a3f re-read. No target/compiler build, execution, live edit, timing . Prior V3 source-only one-site research remains inactive.

## Census (all direct declared driver wrappers)
Tokenize pinned UTF-8 source text by scanning whitespace, line/block comments, complete quoted strings/characters with escape handling, identifier/number/punctuation tokens. Track line numbers. Locate calls to exact names znc_eprintln, znc_println, znc_print followed by open paren and not preceded by fn. Match closing parentheses, splitting top-level argument commas while maintaining nested round/square/curly stacks; quoted tokens never affect delimiters. Recognize an exact _zag_str_concat two-argument call that consumes its entire expression as a binary tree, a single string token as L, a simple identifier/dotted identifier chain as R, and anything else as X; recursively classify only actual concat tree nodes. Scanner analyzed 95,420 tokens. Cross-check independent raw call-name regex count minus three declarations agrees exactly: eprintln 296-1=295; println 71-1=70; print 30-1=29. This is static lexical census, not parser-resolved AST (future typed confirmation mandatory), and not dynamic frequency or all compiler files.
- 394 wrappers: 328 direct literal arguments (255 stderr+newline, 44 stdout+newline, 29 stdout without newline); 66 direct concat trees (40 stderr+newline, 26 stdout+newline).
- Of 66, 32 exactly L+R (15 stderr, 17 stdout); 18 deeper L/R-only trees (16 stderr, 2 stdout); 9 with numeric formatting calls; 7 with other calls, including one or both of command label creation and field formatting. All 66 have an immediate left-root L. Across them, 111 explicit concat nodes (32 + 45 + 19 + 15), not counting formats. Every wrapper evaluation invokes znc_label, performing one additional concat; 394 such static wrapper sites must not be confused with a runtime count. Note no arbitrary unknown wrapper arguments were identified in this file; other source modules, direct _zag calls and indirect invocations not covered.
- Distinct raw literal suffix spellings among 328: 273; across all 394 first prefixes: 329 distinct raw spellings. Eleven roots have non-ASCII source chars and two have explicit escapes, so do NOT equate character counts with actual literal byte lengths. A generated future plan must derive exact bytes through existing Sylor decoder, not JS text length. Max raw root literal 149 chars; count only raw spelling not decoded size. No aggregate performance claim or dynamic frequency assumption.
- Stable tree topologies: 32 (L,R); 13 (L,(R,L)); 4 (L,(R,(L,(R,L)))); 1 (L,(R,(L,R))). Thus the outer root fusion applies to these 50 syntactic prospects if binding, alias, lifetime and effects are individually proved. Additional numeric/unknown call trees are refused from automated reassociation pending exact call allocation/ownership/effect/argument ordering facts. A simple R can be a previously owned string; do not free merely by syntactic classification.

## Concrete row index
### twoLeaf (32)
- 573/eprintln: L | f.name
- 1282/eprintln: L | a
- 1282/println: L | linked
- 1332/println: L | out
- 1335/println: L | out
- 1335/println: L | out
- 1338/println: L | out
- 1760/eprintln: L | target
- 1895/println: L | out
- 1934/println: L | out
- 1951/println: L | out
- 2153/eprintln: L | f.name
- 2211/println: L | out
- 2212/println: L | out
- 2244/eprintln: L | arg
- 2284/eprintln: L | manifest
- 2292/eprintln: L | manifest
- 2556/println: L | out
- 2557/println: L | out
- 3182/eprintln: L | p.diagnostic
- 3246/eprintln: L | selected
- 5373/println: L | output
- 5406/println: L | target
- 5591/eprintln: L | arg
- 5849/eprintln: L | p.diagnostic
- 6921/eprintln: L | path
- 7071/eprintln: L | selected_cpu.diagnostic
- 7358/eprintln: L | arg
- 7368/eprintln: L | result.error
- 7951/println: L | out
- 7974/println: L | out
- 7983/println: L | out

### stableTree (18)
- 1572/eprintln: L | kind | L | nm | L
- 2838/eprintln: L | n | L
- 2841/eprintln: L | n | L
- 3471/eprintln: L | name | L
- 3471/eprintln: L | name | L
- 3556/eprintln: L | f.name | L
- 3556/eprintln: L | f.name | L
- 3654/eprintln: L | owner | L | shown | L
- 5267/eprintln: L | operation | L
- 5283/eprintln: L | operation | L | symbol | L
- 5284/eprintln: L | operation | L | symbol | L
- 5725/eprintln: L | operation | L | parsed.diagnostic
- 5734/eprintln: L | parsed.diagnostic | L
- 5936/eprintln: L | variable | L
- 6669/eprintln: L | edge.specifier | L
- 6701/eprintln: L | target | L
- 7160/println: L | got_c | L
- 7920/println: L | foreground_profile_use.reason | L

### numericFormat (9)
- 1443/eprintln: L | fnid.name | L | _zag_i64_to_str() | L | _zag_i64_to_str() | L | fname | L
- 2043/eprintln: L | _zag_i64_to_str()
- 2562/println: L | _zag_i64_to_str()
- 5142/eprintln: L | _zag_i64_to_str()
- 7064/eprintln: L | _zag_i64_to_str()
- 7700/eprintln: L | _zag_i64_to_str()
- 7912/println: L | _zag_i64_to_str()
- 7912/println: L | _zag_i64_to_str()
- 7915/println: L | _zag_i64_to_str() | L | _zag_i64_to_str() | L

### otherCall (7)
- 2730/println: L | fc_fields() | L | fc_fields()
- 4702/eprintln: L | znc_label()
- 6537/eprintln: L | _zag_i64_to_str() | L | znc_label()
- 6539/eprintln: L | _zag_i64_to_str() | L | znc_label()
- 6941/println: L | znc_label()
- 7510/eprintln: L | znc_label()
- 7912/println: L | fc_fields() | L | fc_fields()

## Derived transformation and proof (bounded source plan, not active pass)
Fix three leaking central wrappers independently, if separately reviewed: bind their own znc_label(suffix) result to a named []u8, emit using same primitive, then _zag_str_free(label). Do not free suffix. This fixes the wrapper's hidden allocation lifetime; it does not remove a copy, does not cure every input concat leak, and does not establish 2027 whole-source strict qualification. No false authority from analyzer accepting a string as handed off.
For exact literal roots C+L and D=C(Prefix, Tail), consider compile-time byte identity: K=existing pure borrowed command literal from znc_command() (current exact "archimedes" 10 ASCII bytes), A=decoded existing left-root literal bytes. Precompose P=K||A in immutable data. Prove unique original source anchor, exact decoding and P[0..Klen]=K, P[Klen..len]=A; record source digest, ownership and resolved sink/concat identities. P may be projected as borrowed []u8, never freed, only with typed, read-only static provenance and a valid lifetime proof. Read the actual command once in the guarded local path. Require full byte equality including length, not prefix-only match; under current pinned command literal pure read. If actual command differs (shorter/longer/same-length different, empty or non-ASCII), use old dynamic command and A recovered from P's fixed reviewed byte boundary. Do not infer this proves future allocating/effectful command behavior.
For one-literal sink, guard true emits P via **named []u8**, no allocating concat. False: let owned = _zag_str_concat(command,P[Klen..P.len]); emit(owned); _zag_str_free(owned). For exact L+R root, evaluate R once in source order, borrow the descriptor, guard true named whole=_zag_str_concat(P,R); after synchronous emit free whole; false rebuild suffix then labeled whole, emit then release both. Never free R because of this local rewrite. For nested stable tree (e.g. L,(R1,(L2,(R2,L3)))) the rest tree remains associated as before; capture R1 then R2 once in original left-to-right evaluation order (valid immutable nonescaping byte views), build inner concat temporaries in the same bottom-up tree order, bind and explicitly release only each known allocated temporary after last borrow. Preserve same root tail and do guarded P concat or baseline suffix+command concat. No need raw memcpy, pointer arithmetic, new runtime ABI, generic optimizer ownership exemption, or a broad 2027 borrow contract. Refuse if the exact source tree is not rooted in a literal, indirect or override callee differs from pinned native routines, any unknown/retaining/effectful leaf, intervening alias change, unstable view, use-after-consume proof unavailable, source digest/decoder/edition/target drift, output sink mismatch, branch/return/exception structure cannot be mapped, or finite source budget exceeded (selected trees at most 4 explicit concat nodes for first phase). No new strength for malformed slices, unrepresentable total lengths, OOM, short write handling, telemetry or allocator schedule. Proof domain is valid stable slices, representable full original totals, successful allocations and paths where allocator behavior, allocation identity, counts, live/peak allocation measurements and failure behavior are not observable requirements. The independent wrapper cleanup intentionally changes allocator telemetry and remains a separate proposal. No split writes/writev substitution, no mixing streams, and no merging adjacent output calls.

### Cost proof in that admitted domain
For a literal-only site with suffix length S and command Klen=k, baseline newly allocates payload (k+S) and copies exactly k+S; fast route zero copying/zero string allocation (static already present at data image start); guard adds descriptor projection/length check and at most k byte comparisons. Fallback retains dynamic concat/copy then explicit release. For any selected direct root concat C(A,Tail) where S=|A|+|Tail|, baseline root produces S-byte payload then wrapper produces k+S-byte payload. New fast root C(P,Tail) produces only k+S; root saves exactly S copied/requested payload bytes and one concat result (including one transient native return descriptor). Inner Tail subtree retains exact same work unless separately independently improved. Allocator rounds physical capacities; no RSS claim. All 50 stable shapes and all 328 literal sites *could* remove one concat per dynamic evaluation, under individual proven admission, not a measured count or gain; don't multiply site count by an unknown frequency. Even static route can lose in wall-clock for very short messages or increase binary size/branch count. Original successful-path output sites are low-frequency and most diagnostics cold. Whole-compiler-performance claim unsupported. Require protected code size, cold/warm, normal build/output, diagnostic stress timing and unchanged representative workloads under actual quiet runs. Inlining 378 guards needlessly may bloat the executable; bounded compiler-generated shared plan dedup by exact decoded prefix, then measure; pure command repeated guard hoist only with exact effect/immutable lifetime proof. Distinct raw prefix counts not interned size claims.

### Native stream boundary trap discovered
x86 ncodegen.syl:3434–3451 direct _zag_println("literal") explicitly merges payload and newline into one interned buffer and one write. But an identifier typed []u8 enters nonliteral branch 3468–3485: payload write and separate newline, which is what the existing wrapper uses. Therefore even a statically composed literal must be a named []u8 binding at sink, never direct literal println. If lowering optimizes to a literal, check actual generated write sequence and reject. ARM acodegen.syl:5111–5134 emits payload then separate newline for slice. x86 8395–8402 / ARM 8216–8220 print support uses stdout fd1 for one write, no newline except println. Stderr _zag_eprintln on the pinned native backends retains its message write+newline separately. Existing wrapper arguments may be borrowed; free only its concat result. This is a concrete counterexample against blind string-literal folding despite identical stdout bytes.

## Representative candidate set for independent review, no source edit
First isolate central wrapper cleanup as its own change. Then six exact anchors (one occurrence each in pinned driver; exact lexical context preserved):
1. line 1274 `znc_eprintln(" i686: cannot read source")` (one literal stderr).
2. line 2734 `znc_println(" cache: MISS stored machine code and data; lowering_calls=1")` (one literal stdout+newline, strong boundary test; do not alter cache control).
3. line 976 `znc_print(": error: @link library '")` (literal stdout lacking newline; next _zag_print and _zag_println must stay separate and unchanged).
4. line 573 existing V3 `znc_eprintln(_zag_str_concat(" macos-arm64: unsupported external symbol or ABI: ", f.name))` exact first warning.
5. line 1332 `znc_println(_zag_str_concat(": wrote i686 Sylor Linux driver ET_REL ",out))` (ordinary2 leaf stdout with dynamic path and original return untouched).
6. line 1572 in znc_dup_report(kind,nm) exact outer `: error: duplicate ` and tail C(kind,C(" definition '",C(nm,"'"))); both are borrowed params; capture kind before nm, preserve association and named temporary release. Existing simple function neither changes inputs nor branches; first nested representative.
Keep line 1760 simple error, line 2153 field read, line 3182/5849 duplicated generic diagnostic text, line 3471 nested stable names and line 7920 profile reason as unseen holdouts for growth admission, not candidate edits. Explicitly hold 2841 analyzer summary because its R n is separately bound from _zag_i64_to_str at 2836 and leaks on original branches; local composition rewrite can't claim that owner fixed. Need a separate CFG review to discharge n on both return paths. Hold line 1443 two formatting acquisitions and nested diagnostic, and line 2730 fc_fields calls; do not claim pure or retain policy from spelling. Exact stable syntax classification is not an automatic acceptance or one-proof-fits-all.
Negative controls: dynamic command shorter/longer/equal-length different/NUL bytes; zero/empty dynamic slice, multibyte and embedded NUL bytes in synthetic source fixture; quote/escape/UTF8 decoder parity; left-right effectful leaf or mutation of an aliased buffer between sibling subexpressions must refuse; an owned numeric result requires explicit owner witness; direct literal println must refuse as sink boundary mismatch; multiwrite line976 must never coalesce; unrepresentable lengths/allocator failure remain outside proof. Verify none of the caller-owned refs are freed, all newly allocated inner/outer temps released exactly once, no use after free, check normalized analyzer sites (don't count line shift), exact byte-level stream and syscall grouping via a separately permitted future harness, test both native hosts and old/current editions. No OS/architecture runtime claim, no speed, and no change to pri.

## Independent source review
A second source-only lexical parser reproduced 394 call sites, all five category counts, 111 explicit concat nodes and 329 distinct raw root spellings. The pinned x86 and ARM native stream boundaries and conditional S-byte saving were confirmed. This review is a research checkpoint only: implementation, runtime behavior, benchmarking and generalization remain unverified.
