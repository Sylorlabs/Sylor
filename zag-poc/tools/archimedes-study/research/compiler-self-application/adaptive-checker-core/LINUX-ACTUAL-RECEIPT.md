# Actual Linux x86-64 adaptive checker-core source package gate — PASS

Research-only, 2027-01-01. Exact source pin Sylorlabs/Sylor codex/sylor-2027 d31215e9a68c29f5d7f5b1419b02af9c0c073eed; original source fixture commit d0fcbcb4ed0713b0bbd790f025f2399d26b36216. Source directory:
https://github.com/Sylorlabs/Sylor/tree/d31215e9a68c29f5d7f5b1419b02af9c0c073eed/zag-poc/tools/archimedes-study/research/compiler-self-application/adaptive-checker-core

## Exact provenance, not a newly rebuilt current release
Linux x86-64 cloud executor, native static PIE target. No separate physical bare-metal assertion. The existing independently verified research G0 compiler (SHA-256 f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea, 12,338,896 bytes) was used. It is the source-built a982701bc03c049727c0dae4e48c24d812dffb04 compiler plus one research-only build_evidence.syl candidate, not an unmodified current production compiler. Prior six interleaved fixed-point images byte-identical to G0 and ordinary 2027 oracle were documented:
https://github.com/Sylorlabs/Sylor/tree/d31215e9a68c29f5d7f5b1419b02af9c0c073eed/zag-poc/tools/archimedes-study/research/self-application-admission/native-policy-candidate/linux-self-application
Prior one-file candidate's explicit mode/evidence path is not used here. Public compare a982701→d31215e reports 13 commits, all 137 changed files under research; compare 2110a4db86f40283288413acac94d72b6c060674→d31215e reports 10 commits, all 122 changed files under research. This supports current implementation compatibility, not current stock binary byte parity or new bootstrap. Runtime rt.syl exact SHA-256 04c1b080f1a5478dc6ad1429fea0f4282bc47b257cff8346cf70e2c484450e4a, local receipt and 2110 source agree. Compiler+runtime were copied to private isolated tool directory only after digest validation; no network, no installs, no user computer access, no source/default changes.

Source exact before and after:
- main.syl 3,190 bytes SHA-256 a174130627616b1b5f6b657f6d8dabc8acd909c08f7131249c26a283bf07dc45, Git blob363bdbbe6b9b62c151a015ab36623afb19c7deec.
- sylor.mod 78 bytes SHA-256 fba5e65285bf99a0c1d348284e6a5847006c2b08723a33e20224c7bffaf9d664, Git bloba2998a4411723199bd07b582b033d0193e725f61.
Actual original compiler checker core type + parser/wrap functions, 13 canonical accepted strings/17 refusals/8 wrapping arithmetic cases. **Sub-checker only**, not full ZIR checker, cross-ISA bytecode or adaptive feature cache.

## Actual commands (path redacted, all from owned temporary research paths)
Set ARCHIMEDES to exact proven G0 native binary above, copied with matching std/rt.syl sibling; private HOME/TMPDIR, PATH only /usr/bin:/bin, no inherited secrets. Copy exact fixture files to two separate equivalent project directories; metadata-only edition2027. Execute actual sequence with fresh receiver and HOME:
```sh
# from first project
"$ARCHIMEDES" pack main.syl -o "$RECEIVER/checker.sylor"
# from isolated receiver
"$ARCHIMEDES" run "$RECEIVER/checker.sylor" --no-cache --report
# from first project, separate direct native oracle
"$ARCHIMEDES" main.syl -o "$WORK/native-oracle" --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict
"$WORK/native-oracle"
# from second equivalent project
"$ARCHIMEDES" pack main.syl -o "$RECEIVER/checker-equivalent.sylor"
cmp "$RECEIVER/checker.sylor" "$RECEIVER/checker-equivalent.sylor"
# from receiver, verify exact package digest and empty cache before:
"$ARCHIMEDES" run "$RECEIVER/checker.sylor" --report
"$ARCHIMEDES" run "$RECEIVER/checker.sylor" --report
```
Each actual process bounded 60 seconds and allowed only synthetic fixture; exit0 all seven commands (including direct compile+run and second pack). The repeated cmp check actually used Python byte equality, shown shell cmp is equivalent runnable verification. Direct --analyze-strict explicit; never disabled analyzer. Package default route uses existing native prepare policy. Stop on any failure; no retries or relaxed gate.

Actual stdout all four execution invocations (native oracle, no-cache, cold, warm) exactly:
```text
ZIR literal and wrap checker core: 38 cases PASS
```
49 bytes including terminal LF, SHA256 a5d96860673e2caa04b4489ea12b58cca1270da024f7c1d49608f306cb13a166. Actual pack and equivalent pack stdout/stderr empty, exit0. Direct native compile produced static PIE with 8,891-byte main and zero external build tools; empty stderr, exit0; full image12,701 bytes SHA256 449f963baaa3c4cf0c67b29d68b4b5335d415fcdee79b0a50e75d9e6978545cc. No-cache emitted `archimedes universal: run cache=disabled` then linux-x86_64 and actual compile static PIE; cold emitted cache=miss then linux-x86_64 and actual compile; warm emitted cache=hit then linux-x86_64, no compile. Empty cache independently checked before cold. Exact original package before/after and equivalent package all byte-identical 3,301 bytes SHA256 d69791364f32bb0fe1fdfacf740f0ce60612f87b4ea4fbf4d9d29dc91b85efc3.
Read-only parse of actual cached frame per pinned universal_format little-endian wire: SYLOR-NATIVE-LAUNCH-3, 16,141 bytes, target linux-x86_64, profile ID0, compiler identity field56 bytes (value not shared), exact 3,301-byte package stored, cached executable bytes12,701 SHA256 449f963baaa3c4cf0c67b29d68b4b5335d415fcdee79b0a50e75d9e6978545cc, full byte equality to the direct strict native oracle; checksum field25 bytes, all frame bytes consumed. Actual launcher had already accepted the cache (warm hit). No raw opaque executable or private compiler identity bytes included in this note.

## Raw evidence retained in authorized isolated cloud folder
Hashes of original receipts and log streams retained with source. Raw receipt argv contains local path, do not publish raw files without redaction. These exact raw hashes are integrity anchors, not claims that path-redacted transcript matches raw bytes:
- receipt.json c2c1a078e219d774d2c0e7619cdf8a3dde528899179ceeb5d6d8219a587370e2
- receipt-extended.json 85c69a32f7cc3912f6b2ed2f7a9a4220b01f32a199da3cf49b0d6dba7f295e81
- all four execution stdout a5d96860673e2caa04b4489ea12b58cca1270da024f7c1d49608f306cb13a166
- pack/pack-equivalent stdout/stderr, native-oracle stderr, native-compile stderr are empty SHA e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- native-compile stdout cfb1447fa74de82770876e7cbf4ed976b7eb9c2c6d67f1d5e5c8eea6e1acb5d3
- run-no-cache stderr fd5c9bdf591cd71c87acbc8728edb0caa022a7ef08a36aa636a0dcaac134d134
- run-cold stderr cd626acb95913b028b64c1cea3178a5e67cb168dd0c5e17863beed20903e7cc7
- run-warm stderr 1d710c2d30578ac950381ef4e5f023a21063d0754f0e5bcc92b0ae8e19517ce6

## Actual synthetic source-only package bytes (standard Base64, no executable or secret)
This is the real 3301B generated .sylor file, SYLOR-SOURCE-1\n format, containing the public exact checker-core fixture source. Decode base64, verify SHA-256 d69791364f32bb0fe1fdfacf740f0ce60612f87b4ea4fbf4d9d29dc91b85efc3, write only to research artifact path if authorized.
The exact 3,301-byte source-only artifact accompanies this receipt as `checker-core-linux.sylor`. Its byte SHA-256 is independently verified against the actual run receipt. No native binaries or raw cache/compiler identities are included.

Limit: same Linux x86-64 host only. This proves deterministic packaging, real isolated native preparation, exact cache-free/cold/warm behavior and image parity on compatible verified research compiler. No native second host, no Windows/ternary, no direct clean OS launch without Archimedes host, no portable Wasm full checker, no timing or performance gain, no CPU-feature cache experiment. No additional native work performed.
Independent checkpoint verification decoded the exact package (3,301 bytes), matched SHA-256 d69791364f32bb0fe1fdfacf740f0ce60612f87b4ea4fbf4d9d29dc91b85efc3 and parsed the pinned SYLOR-SOURCE-1 envelope. It has one `main.syl` entry, whose 3,190 bytes exactly match the fixture checked into this research directory, plus the format checksum. No native compiler or cache executable is included. This verifies the delivered artifact identity, not a second host execution.
