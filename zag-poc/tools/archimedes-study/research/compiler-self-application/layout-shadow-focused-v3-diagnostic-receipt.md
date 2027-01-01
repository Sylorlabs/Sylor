# Actual Archimedes focused layout-demand V3 diagnostic gate

**Actual strict-compiled focused diagnostic, no generated-code change or performance claim.** The upstream normal strict prequalification ran four exact synthetic edition2026 positives and one negative (negative normal native lowering refusal, not analyzer refusal). Only the exact four positives were passed to direct focused x86 lowering. All baseline and shadow drivers/targets passed, emitted focused target images byte-identical per case. No actual whole-compiler Cg source consumption, timing, activation, native self-host or default promotion.

## Provenance and actual compile

Public pin 8fe6a6a10e93328cb103a9b5350faecc38baf114, source-copy pin 2110a4db86f40283288413acac94d72b6c060674, exact std tree e06a57b0c1a03c8208d19945f5440c1ce5ffec0f, selfhost tree e3963149c3e82ecd12678a745518a7595b185659, original edition2026 manifest 5026b738631d6ee16ad58cbb0e1356841f0aebdb. G0 SHA256 f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea. Same focused driver source SHA256 c2a725eb06286a6d50e6817f496d80b93bb83ec2be2e86bcd894d8be8321b8fd, actual declared relative closure 43 files and91 edges (unchanged outside two exact recipe source paths). Unchanged baseline driver image SHA256 aaca56bc48c80a7afe699c0882d8adaca3a831ef751bd0d7c80af19fdf40026b, earlier strict compile exit0.

Exact independently reviewed V3 source recipe SHA256 77be5c6598f75d7d6ce526eb6271b0765521facee57989ee9267baea5785c2c4, only two unique context replacements and helper append in candidate. Exact source pre/post SHA256:

| Path | Before | After |
|---|---|---|
| ncodegen_layout.syl | 098693d30f96a0424b082f09c8ae61a8ef753a66afbc03596feec7365c5a1770 | 739da36f759f4344ec105fa1ab9f7ac6ab2e2347472df5e900ca0de7d99a9ec6 |
| ncodegen.syl | 4dc63e14aef94246da2e150648cf03a9c40b29bbca0362a7cf6455bde6a3bb5a | b48ee79eb43c720174d52a26c8afda2e6f02d8cec4adcd80ae40ada19bf4a009 |

Actual one new candidate compile cap240, matching baseline command with path placeholders:

```sh
timeout 240 <G0> selfhost/native/layout_shadow_focused.syl --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict -o <new-image>
```

Exit0, stderr empty, native image SHA256 a1c85f093bddb41713fc54a2265d767ea6ec1f6aeff11012e3537ae208ba1cb7. Compiler stdout SHA256 cbb3e6697344189b70bd3abd43a38efbd6546a1c125081d397b152a0d9c0e731 (contains isolated output path, not published), reported 3,496,911 main bytes, zero external tools. All declared closure file hashes rechecked unchanged after build (candidate changed source hashes tracked explicitly). Fresh project metadata may be emitted despite no-cache options; no prior/shared index was reused.

## Actual focused execution and count receipts

Exact prequalification fixture pack SHA256 200d418d1995b984d720f752657c12258a84dcf995afe7a2ed963f08e4a14bd7. Normal strict prequalification receipt 18944645025f776e64713402aed020048bab53dcaaa6b35926ea4fe28f1f3115. Each direct baseline and candidate invocation receives the same verified prequalified source string and new absent artifact filename, own directory, empty environment, cap60s; generated target each run cap30s, empty environment. All driver exits0/stderr0, exact three-line baseline driver footer preserved in candidate after diagnostic output. All target exit/stdout/stderr exact expected and candidate-vs-baseline focused ELF SHA256 equal:

| Fixture | Actual diagnostic | Focused target image SHA256 | Target result |
|---|---|---|---|
| scalar16 | match | 981cef8bb8ff1acc1e45d3a1c9e49f98a9630e67fc81526475da90b2eb6f32b7 | exit15, empty stdout |
| multiword-last-ordered | match | ebca76d178052b56030c92a196239e244d8f9157645634f0b0c749a84ead3c50 | exit31, exact prior 41B ordered stdout |
| generic-last | match | 7c7256fb1537d9547f48f06f34481e22848d21a3c2b427f773f0c537e8128c28 | exit31, empty stdout |
| missing-default | refuse-owner | c61059134cda72f5e6c83f20cc17faa96f25b386711728b7aefd03b88ad0023e | exit15, empty stdout |

Actual diagnostic numbers in the isolated comparison then unchanged lowering:

| Case | compared rows | actual old counted prefix queries in comparison | necessary prefix demands | actual top-level prospective validation calls | nested budget used | matched aggregate extent bytes | separate actual total query |
|---|---:|---:|---:|---:|---:|---:|---:|
| scalar16 |16|120|15|16|16|128|1|
| multiword-last-ordered |16|120|15|16|18|136|1|
| generic-last |16|120|15|16|18|136|1|

Missing-default explicit xrls:refuse-owner; old actual output remains identical. The generic Box[i32] nested last-field case actually matches the declared ordinary subset in this diagnostic, not proof of Cg's different actual ArrayList specialization owners or generic lifetime. Actual ordered target stdout SHA256 7e41ff6b9006d80eca9bd1c5a9c7f34f51bc8a6506ee70ac249159eb64145b84 (15,16,14,...,0, LF), all stderr empty. Unknown-field negative was refused in actual **normal strict CLI native lowering**, never passed to these direct focused drivers.

Count interpretation: old120 counts actual preceding-field width queries performed by duplicated diagnostic comparison calls; prospective15 is necessary prefix demand, actual16 validates full record incl final field plus nested budget as reported. Separate actual aggregate-total count1 includes recursive real baseline total computation not included in prefix count. Original production offset queries still execute, no work eliminated in diagnostic artifact, and no proof of dynamic production baseline counts. Do not describe this as actual 120→15 compiler speedup. Correctness parity is focused direct emitter baseline-vs-shadow, not normal production CLI route identity; normal CLI prequalification verifies source/runtime only. No absolute timing, allocation lookup overhead claim, full strict compiler build, full compiler-source Cg consumption, typed owner/mutation lease authority, output substitution or recursive improvement yet.

Raw private receipts preserved; hashes only (no private paths): preflight 3e9aa223a2fe8d2923ae4549ea115575ffe88a20a5ece7c4ba6f67bff4c4d52b; candidate build d4b1e865ec93ade7538db59ae8b78840015b85defcf107c07ffe5feaebd47593; baseline focused execution ddcb7d1444743df6d5a3c23e94f0f4b0b2674ad2ce77576c8eb33420b3035dd6; V3 focused execution 515261639d7897214a2181ae08d2813b9daeb09c4e0b5b65b78d1884bbeebb16. Next independent review actual source/results and additional falsifiers before any actual own-compiler input consumption or later lean-plan research; no default activation.
