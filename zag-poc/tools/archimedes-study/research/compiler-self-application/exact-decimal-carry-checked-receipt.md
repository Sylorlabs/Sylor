# Exact decimal cap carry: matched checked native and ownership gate

Actual bounded Linux x86-64 follow-up to the strict ordinary gate recorded at public origin checkpoint 4ad7167. Four fresh isolated projects, one compiler invocation each; one execution of each intended positive, no execution of deliberate refusal fixtures, no retries. No performance measurement, current compiler activation, source push or application involvement.

Source public pin 8fe6a6a10e93328cb103a9b5350faecc38baf114; source-copy pin 2110a4db86f40283288413acac94d72b6c060674 with exact previously verified matching trees std e06a57b0c1a03c8208d19945f5440c1ce5ffec0f, selfhost e3963149c3e82ecd12678a745518a7595b185659, tests/decimal cdb058d6ed9d261cfb2c4934bb5da6cd1c4d6c2a. G0 SHA256 f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea. Production decimal baseline SHA256 ca26bb67ba3a6c57376b372388c136b193532f3c4bdbaaaf63bb62d34633c2fb; candidate 70777bb06a8371e0715cfaf64e1a653043e45bf59c8a4229e5ce3848651856f2. Matched expanded fixture **both** SHA256 853adf011cd59a29e80ee0dba0110bda4901c7dadc12c42ba15eca0f22fa6d89. Official unchanged double_free.syl Git blob a9b7a42d487452f9b3c3b57d2d1ef9ae318f3115, SHA256 ea14a4c41312eb829129068311015cf555adf7afeed6ba3ad5004d530d631103.

## Checked native actual result

One fresh strict compile per variant, isolated executable and std, absent preexisting project cache/index, empty PATH, isolated HOME/TMPDIR, LANG=C, edition 2027. Exact flags, with path placeholders:

```sh
timeout 180 <isolated-archimedes> main.syl --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict --safety=checked -o <isolated-image>
```

Both exit 0, stderr 0 bytes, image present. Baseline compile stdout 163 bytes SHA256 b2692e6affbdfce17c2038cd3c9b5d5003a60609a10b33380898b2c9cdbdfe05; candidate 164 bytes SHA256 412bb3e12ba712790cce63f874f34e9c2f2b3ee21d2052e2446efd4e53c983ff, raw compile stdout contains local output path so only hashes retained here. Both compiler invocations generated fresh isolated semantic.record despite no-cache flags; no shared/prior record reused.

One execution each, 30s cap, empty environment, exact six original official runner arguments (same recipe, lengths and hashes as ordinary receipt):
```text
'9' * 4095
'1' + ('0' * 4094) + '0'
'9' * 4096
'0.' + ('0' * 4094) + '1'
'1.' + ('0' * 4094) + '1'
'0.' + ('9' * 4095)
```
SHA256 in order: 755a5117b7f435a6668d43d2ebc5be740c7790dd9daf0e7dd6d3ef4cc060c654, 2a50dfaefa0b7f6a2fad0a1c7ad6995630f813c4f25b9596d1696cbe273ed07c, c18ee9a39242c810d4fb590385a683544ebbfecf330e2c320ecb0b3db3eb7595, 3a4f71f942712c996c7deccb117f0f9eefd1597b08b7dca453e1e3c94734a980, ab03bf382357829418110364eeba8dd59f6df2005bf2f05dd23f5e3b39bac15f, 3b8c59a18905e835d0505f09b55afebebf5bd47a13f65913ad1b77fc503aa188.

Both exit 0, stderr empty, stdout exact 27B ASCII `exact decimal tests passed\n` SHA256 ee01eb6fd1d46d0f9c2661f4a4327c91ecd32bd81ba80cd9ecef5956291d3c4a. Baseline checked image SHA256 dabf7818d2c45800a13a715ae4d8d5504729712cb4fda0160dc610f5e01700bb; candidate e1b2c818adbb61acdb83d36950264473f8c10df3a71fb49172b77525c03e6341. Exact original main tests plus 23 extra directed rows passed in both helper variants. Positive source and fixture hashes rechecked afterward. No allocation-fault injection or private expanded-capacity testing.

## Deliberate ownership refusal actual result

Two separate fresh projects. Exact unchanged official double_free.syl, exact variant std, strict flags:
```sh
timeout 180 <isolated-archimedes> double_free.syl --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict -o <isolated-image>
```
Both exit 1 as required, stdout empty, output artifact absent, no fresh semantic.record, stderr identical 353B SHA256 d1ca4a9ecac8853a70317996048ae73ed4a30418291acfc5e87b40467cf1ee00. Exact observed diagnostic:
```text
error[E0204]: resource read/write is unavailable after move or release in function main
  --> double_free.syl:6:27 (source span)
error[E0204]: resource is released after move, prior release, or only one control-flow path in function main
  --> double_free.syl:6:26 (source span)
archimedes: typed declaration check FAILED for double_free.syl (errors=2)
```

SHA256 of all empty stdout/stderr streams e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. Private full raw machine receipt SHA256 c45c29d40fc81c91e58c7d318d05c2d3fbfcb99b4a8a934131d32614779a0134, excludes no effect claims; raw local paths not published here.

**Scope:** checked native positive and deliberate strict ownership refusal are actual evidence. Neither bypassed strict; official runner with --no-analyze was not used as substitute. No timing, allocator fault injection, private 16384 capacity, full compiler self-host, general exact arithmetic/default deployment or language superiority claim. Same-plan protected C17/C++20 timing is next separately reviewed gate; ordinary and checked results verified before it.
