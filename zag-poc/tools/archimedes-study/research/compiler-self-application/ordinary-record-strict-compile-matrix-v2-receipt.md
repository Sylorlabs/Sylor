# Ordinary record typed correctness V2: actual complete compile-only baseline matrix

Actual reviewed 25 independent normal strict builds on retained G0 Linux x86-64. **14 emitted, 11 refused, all25 complete, zero program executions.** 20 edition2026, five edition2027. No compiler changes/default/promotion, no unsafe negative execution, no timing claims. This is observed compiler admission/refusal, not runtime semantics or a demonstrated incompatible-value executable.

Public source pin 8fe6a6a10e93328cb103a9b5350faecc38baf114. Retained compiler SHA f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea; whole source Git trees verified selfhost e3963149c3e82ecd12678a745518a7595b185659/std e06a57b0c1a03c8208d19945f5440c1ce5ffec0f; typed.syl blob a541476efef1d759069cc8b29e371f9b3126d787 and actual std/rt blob73e930e8fc6420d20c72b124ca15a969e9281c5a. Source pack SHA597a91319f952181dab703de739e60867ffebdaf34774bef835003556d1364a9, prereg manifest plan SHAe039a97214707ebe731067c7918616e3a6fd982aca8eb8ab3053877a66cc2d4e. Separate nearest per-case own manifest bytes exactly:
```
name = "fixture"
version = "0"
edition = "2026"
```
(with LF after last line); SHA98de416a2e19f75d6d79c5303c8f8ba98a0cb2bac4d6fa39d3921a0e736cf227. Exact 2027 variant only edition string changed, SHA13be1589676467125726a7452fd11efb55a0f29836d7d1ac158821ea19c6178e. Actual compiler invoked inside each own isolated root containing original retained compiler/selfhost/std; only intentional side effect case imports existing std/rt; no bare print. One compile each: `archimedes main.syl --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict -o output-native`, fresh absent output, normal flags, 90s case/720s global cap. No retries, no incomplete cases, no artifact was ever executed. All emitted cases stderr empty. Raw receipt SHA f03748dfe00955d10edd9a368536127c5e60f68bf7d7b10ea164a15364eafc24, individual source/artifact/diagnostic hashes preserved. Phase interpretation below from actual stdout and stderr; initial generic raw classifier labeled some "other refusal", including parser E0010 that was stdout.

|Case|Edition|Actual compile phase/exit|
|---|---|---|
|ordinary-partial|2026|emitted0|
|ordinary-empty|2026|emitted0|
|ordinary-complete-order|2026|emitted0|
|ordinary-bool-positive|2026|emitted0|
|ordinary-bool-incompatible|2026|strict analyzer B0103 unused f, exit1|
|shorthand-bool-incompatible|2026|typed E0203 expected bool found i32, exit1|
|shorthand-incomplete|2026|typed E0204 record shorthand requires b, exit1|
|duplicate-ordinary|2026|parser E0010 duplicate record field (stdout), exit1|
|unknown-ordinary|2026|strict analyzer B0103 unused p, exit1|
|ordinary-numeric-historical|2026|emitted0|
|generic-ordinary|2026|emitted0|
|inferred-ordinary|2026|emitted0|
|shorthand-complete|2026|emitted0|
|mixed-complete|2026|emitted0|
|mixed-incomplete|2026|typed E0204 record shorthand requires c, exit1|
|packed-positive-2027|2027|emitted0|
|packed-negative-2026|2026|E0200 machine-control syntax requires edition2027; source not compiled, exit1|
|nested-positive|2026|emitted0|
|nested-incompatible|2026|strict analyzer B0103 unused o, exit1|
|slice-positive|2026|emitted0|
|slice-incompatible|2026|strict analyzer B0103 unused t, exit1|
|ordinary-bool-positive-2027|2027|emitted0|
|ordinary-bool-incompatible-2027|2027|strict analyzer B0103 unused f, exit1|
|shorthand-bool-incompatible-2027|2027|typed E0203 expected bool found i32, exit1|
|ordinary-partial-2027|2027|emitted0|

Key result: dotted ordinary bool<-i32 in both editions reached strict analyzer and stopped on unused local, whereas shorthand same known incompatible pair stopped in typed pass. This is concrete confirmation of **different observed validation phase**, not proof the ordinary incompatible value can emit an executable, and not a runtime defect. Other ordinary negatives unknown/nested/slice similarly hit unrelated strict unused-local warning, so their exact native refusal phase is unobserved in this matrix (prior separate unknown-field fixture native refusal remains distinct). All 11 refusals had no output artifact. Matching positive omissions/empty/mixed/complete/nested/slice/generic/inferred/packed2027 all emitted, but no runtime value/order/default/packing proof. Inferred ordinary and complete shorthand happened to yield exact same full image SHA f477f6146af7306c07e47a87961811c0cc4581033d43c234bbf3b6cb1d1a7e0b, no semantic claim.

14 emitted images are tiny fixture artifacts, not release files. No native result, no active typed proof/optimization, no altered language policy. Next optional compile-only changed negative control must remove incidental unused-local confound using the existing analyzer's explicitly intended underscore discard or a genuine field read, exact same incompatible initializer and normal strict flags. This is a new separately reviewed source test, never execute any emitted output. Do not weaken checker or claim bug beyond observed phase. Prior source diagnosis and observer recipe remain research-only.
