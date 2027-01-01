# Actual generated focused compiler G2 correctness and G2→G3 byte-fixpoint

**Actual focused source self-host correctness. No full znc CLI bootstrap, no speed, no active optimizer.** Prior V3 diagnostic generated a focused compiler from unchanged original source; its baseline and shadow output were byte-identical. The generated source was original uninstrumented compiler source, not the V3 diagnostic implementation. This follow-up actually executed that generated image, and separately built one next generation on the identical original source graph. G3 itself was not executed.

Exact original source public pin 8fe6a6a10e93328cb103a9b5350faecc38baf114 (earlier own-source receipt now published in research), copy pin 2110a4db86f40283288413acac94d72b6c060674. Exact std tree e06a57b0c1a03c8208d19945f5440c1ce5ffec0f, selfhost e3963149c3e82ecd12678a745518a7595b185659, edition2026 root manifest 5026b738631d6ee16ad58cbb0e1356841f0aebdb. Exact prior normal strict focused root 983B SHA256 c2a725eb06286a6d50e6817f496d80b93bb83ec2be2e86bcd894d8be8321b8fd and 43 declared source files verified. Source originally normal strict compiled; direct focused emitters do not re-run normal CLI typed analysis. Prior own-source raw diagnostic receipt SHA256 129350c7fbf046d18a47b529614963b91d5702a18b6537bba7856f11eebd8a12. Prior baseline and shadow emitted identical complete G2 image 3,856,943B SHA256 afe375312cc8a1c0fedb15e2f010f724badf1859b0a237dd1830f4b2f6b7f04f. Rechecked complete byte equality between both provenance-role images, so one identical G2 image tested.

## Actual G2 synthetic correctness (four exact prequalified positives)

Normal strict prequalification raw receipt SHA256 18944645025f776e64713402aed020048bab53dcaaa6b35926ea4fe28f1f3115; focused baseline receipt ddcb7d1444743df6d5a3c23e94f0f4b0b2674ad2ce77576c8eb33420b3035dd6; focused shadow receipt 515261639d7897214a2181ae08d2813b9daeb09c4e0b5b65b78d1884bbeebb16. Exact fixture pack SHA256 200d418d1995b984d720f752657c12258a84dcf995afe7a2ed963f08e4a14bd7. Each isolated invocation supplies exact prequalified source bytes argv and absent output path, cap60s, empty env. All G2 driver exits0, stderr0, three-line footer identical prior uninstrumented baseline focused. Each emitted target complete bytes equal prior focused baseline AND shadow. Each target actual run cap30s, empty env, all exact expected exit/stdout/stderr.

| Fixture | G2-generated target SHA256 (identical prior focused) | Target exit | stdout |
|---|---|---:|---|
| scalar16 | 981cef8bb8ff1acc1e45d3a1c9e49f98a9630e67fc81526475da90b2eb6f32b7 | 15 | empty |
| multiword-last-ordered | ebca76d178052b56030c92a196239e244d8f9157645634f0b0c749a84ead3c50 | 31 | exact prior 41B |
| generic-last | 7c7256fb1537d9547f48f06f34481e22848d21a3c2b427f773f0c537e8128c28 | 31 | empty |
| missing-default | c61059134cda72f5e6c83f20cc17faa96f25b386711728b7aefd03b88ad0023e | 15 | empty |

All stderr empty; ordered stdout exact LF lines15,16,14..0 SHA256 7e41ff6b9006d80eca9bd1c5a9c7f34f51bc8a6506ee70ac249159eb64145b84. Negative fixture previously normal strict native lowering rejection not passed to G2. As expected G2 uninstrumented original source did not emit xrls diagnostics. Raw G2 fixture receipt SHA256 ff12c8f5c18a14143151017c539a80a67166917dbc93fdea8cd3ad6ff2049459.

## Separately authorized actual G2→G3 fixed focused source

One new fresh exact pinned source archive, same root source 983B and 43 declared source files reverified against original prior receipt; no source mutation. G2 invocation argv exact root source and new absent output, cwd original selfhost/native in isolated archive, empty environment, cap240s. Actual parser/import and direct focused x86 emit path, no legacy --no-analyze substitute or external service. Exit0, stderr0. Exact footer stdout LF lines 808802,3699440,154159, same prior focused own-source footer SHA256 e7a1c31f51ab0a476602b6ac0176b9ab2f1d1b8f43e668d481ebf9d7f392c9f6. Complete declared source closure hashes unchanged.

Actual G3 static focused compiler ELF 3,856,943B SHA256 afe375312cc8a1c0fedb15e2f010f724badf1859b0a237dd1830f4b2f6b7f04f, independently compared complete bytes to G2 (cmp equal). Raw G2→G3 receipt SHA256 6ec42fade9b4538b3e63b86dd92eb1d01351669910f7f4590ba232b444ee7adc. G3 was not executed. Neither raw artifacts/local paths nor accounts appear in this public-safe note.

This is an actual stable focused compiler self-host fixpoint with independently observed G2 program-output controls, not a whole production compiler G2/G3 proof, not evidence of active layout algorithm or measured acceleration. The V3 diagnostic still runs original lowering and duplicates comparison work, and source graph input unchanged from original; G2/G3 complete identity correct but no self-improvement claim. Active layout-demand owner/generation/extent proof and independently protected performance→efficiency admission remain separate research.
