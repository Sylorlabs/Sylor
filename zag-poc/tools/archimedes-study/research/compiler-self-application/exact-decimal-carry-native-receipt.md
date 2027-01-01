# Exact decimal cap carry: strict native ordinary gate

**Actual source-built application gate, not a compiler rebuild or performance result.** Linux x86-64, fresh separate baseline and candidate projects, one compiler invocation and one ordinary execution each.

## Provenance

Public source checkpoint: Sylorlabs/Sylor 8fe6a6a10e93328cb103a9b5350faecc38baf114. Compiler G0 SHA256 f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea, producer a982701bc03c049727c0dae4e48c24d812dffb04. Source archived from 2110a4db86f40283288413acac94d72b6c060674 only after confirming these public commits share the following exact Git trees/blobs:

| Path | Git SHA |
|---|---|
| zag-poc/selfhost | e3963149c3e82ecd12678a745518a7595b185659 |
| zag-poc/std | e06a57b0c1a03c8208d19945f5440c1ce5ffec0f |
| zag-poc/tests/decimal | cdb058d6ed9d261cfb2c4934bb5da6cd1c4d6c2a |
| zag-poc/tests/run_decimal.sh | d390506e6d2292d26bb417e0492f8918f9e2e94f |
| zag-poc/tests/portable.sh | d18afe0df16799447b2c086872c202c21615bf5b |

Candidate modifies the carry helper only in production and adds 23 directed cases to the existing decimal fixture. Exact three-replacement recipe SHA256 dbeb0777b84e6cbd8054b4db198ab91a6f3b674ed589b42562432bae37b0d19e. The original runner remains unchanged. The following SHA256 values were verified before and after native execution:

| Artifact | Baseline | Candidate |
|---|---|---|
| decimal.syl | ca26bb67ba3a6c57376b372388c136b193532f3c4bdbaaaf63bb62d34633c2fb | 70777bb06a8371e0715cfaf64e1a653043e45bf59c8a4229e5ce3848651856f2 |
| main.syl fixture | 62f893c4df790571ac27b51afbc97cddac29cb09d1e29ece393e895dbfbfd0da | 853adf011cd59a29e80ee0dba0110bda4901c7dadc12c42ba15eca0f22fa6d89 |
| run_decimal.sh | 5e390341e4e0eda60662ee68434bdbc5b22cca1fe6dea4c0ae4438e844aa16e1 | same |
| actual native ELF | 15126f3d64dca9d5bfc88ba0ac0ba2072bf7135de7c66433ab0819dcd2cba12c | 62d720391db701d4d45579214ee8e5cff3c9f58200b3d897cb2e49a28ada6618 |

## Actual commands and outcome

Commands shown with relative path placeholders, preserving exact flags; separate copied G0 executables resolve each variant's isolated std. Compile cap 180s, isolated HOME and TMPDIR, empty PATH, LANG=C, fresh project with edition 2027, no preexisting compiler cache:

```sh
timeout 180 <isolated-archimedes> main.syl --target x86-64 --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict -o <isolated-image>
```

Both compiler invocations exit 0, stderr empty, static x86-64 PIE; reported 0 external tools. Despite flags, compiler generated a fresh per-project .zag-cache/zagd/semantic.record and .zagd.semantic-ready; no prior/shared index was reused. This is not a claim that the compiler never writes semantic records. Compile stdout included the isolated output path, and those raw path-bearing logs are not published in this note. Baseline compile stdout 160 bytes SHA256 52e8eb8f98dfad13beb5a2b0da7324b6702a651f8e0cea409f805b4492ba23f8; candidate 161 bytes SHA256 c4e41e323d10f75a3831fdd2344b2ea1ced70a489fbda1edbee631788fb6a272. Both stderr 0 bytes SHA256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.

One ordinary run of each strict-built image, cap 30s and empty environment. The six arguments are the original official runner values, expressed below in reproducible pseudocode:

```text
'9' * 4095
'1' + ('0' * 4094) + '0'
'9' * 4096
'0.' + ('0' * 4094) + '1'
'1.' + ('0' * 4094) + '1'
'0.' + ('9' * 4095)
```

Argument lengths: 4095, 4096, 4096, 4097, 4097, 4097. SHA256 in that order: 755a5117b7f435a6668d43d2ebc5be740c7790dd9daf0e7dd6d3ef4cc060c654, 2a50dfaefa0b7f6a2fad0a1c7ad6995630f813c4f25b9596d1696cbe273ed07c, c18ee9a39242c810d4fb590385a683544ebbfecf330e2c320ecb0b3db3eb7595, 3a4f71f942712c996c7deccb117f0f9eefd1597b08b7dca453e1e3c94734a980, ab03bf382357829418110364eeba8dd59f6df2005bf2f05dd23f5e3b39bac15f, 3b8c59a18905e835d0505f09b55afebebf5bd47a13f65913ad1b77fc503aa188.

Both exit 0, stderr empty, stdout identical to exact expected ASCII 27 bytes including LF: `exact decimal tests passed\n` (SHA256 ee01eb6fd1d46d0f9c2661f4a4327c91ecd32bd81ba80cd9ecef5956291d3c4a). This exercises all original main-fixture checks plus 23 candidate cases (all-nine propagation, decisive pair generation/kill, mixed-scale and negative inputs, effective subtraction signs, below/over-cap and cancellation; output sentinels and live allocator bytes checked).

No checked-mode variant, deliberate double-free refusal, allocator fault injection, private expanded capacity, timing, hardware counter, full self-host, or default compiler change verified here. The exact final carry proof eliminates redundant prepass visits in admitted cases; no speed claim.

## Proposed next correctness gate (not run)

Use the same G0 and exact verified source/fixture variants, freshly isolated separate projects. Add `--safety=checked` to the exact strict command above, not the official runner's legacy `--no-analyze`. One bounded fresh compile and one run per variant, same argument bytes, exact stdout/stderr/exit and candidate directed checks. Require both green. In separate fresh projects compile the unchanged official fixture double_free.syl under strict, require exit 1, no artifact, an actual expected E0204 ownership refusal mentioning release/consumed/double free/no longer live; any other error is a failed gate, no bypass or substitution. Preserve exact logs, expected vs actual, compiler and fixture SHAs. Native ordinary proof remains distinct from checked and ownership refusal. No broad build or timing until this next gate and its review pass.

## Proposed fair timing gate (not run)

Benchmark public decimal add/sub/format with both production helpers, using one identical external fixture body in baseline and candidate rather than timing the differently sized correctness fixtures. Same-plan C17/C++20 implement exact same little-endian digit bytes, allocation size/refusal order and capacity, sign and scale normalization, exact error/status/output, no hidden floating arithmetic or decimal-limb shortcut in this scorecard. Compare both original low-to-high and new high-to-low carry checks in each language, with optimized C/C++ flags -O3 -march=native (matched compiler/version), exact same dataset/loop order and consumed checksums. C/C++ same-plan improvement is work removal, not language superiority. A second scorecard may compare fastest exact decimal implementation but must retain semantics/limits/refusals.

Predeclare workload buckets: normal short currency arithmetic with cap well above span; moderate 32/128 digit explicit-cap mixed-scale decisive cases; actual near-cap 4096 mixed-scale; low carry through long high-nine chain; all-nine propagate with no carry; high generate/refusal; effective same-sign subtraction and opposite-sign fallback. Report separate per-bucket ratios, not only favorable aggregate; representative mixed workload has a fixed distribution including all buckets. Parse/setup outside repeated hot arithmetic measured separately; end-to-end includes identical parse, allocation, format, full complete output oracle and refusal counts. Warm and cold A/A on same binary before and after paired timing; quiet pinned CPU, randomized alternating paired blocks, sufficient repeated work per sample, exact stdout checks offline on all variants; no timing of instrumented work counters. Predeclare stop for A/A instability and no claim on a noisy host. Protected ordinary/short and worst-case rows: no promotion if paired confidence interval demonstrates >5% regression, or if noninferiority cannot be established. Native machine disassembly and separate instrumented prepass/call/allocation counts clarify where work was removed; source visit predictions are not hardware counters. No user machines or current app needed.


## Exact optional source-replay recipe (inert JSON)
```json
{
  "pin": "8fe6a6a10e93328cb103a9b5350faecc38baf114",
  "replacements": [
    {
      "path": "zag-poc/std/decimal.syl",
      "blob": "e7c9f8dca0116883b3bab46f558e043fe877aeb0",
      "old": "fn decimal_has_final_carry(left: @borrows *Decimal, right: @borrows *Decimal,\n    left_shift: i32, right_shift: i32, span: i32) bool {\n    let carry: i32 = 0;\n    let index: i32 = 0;\n    while (index < span) {\n        let a: i32 = decimal_digit(left, index - left_shift);\n        let b: i32 = decimal_digit(right, index - right_shift);\n        carry = ((a + b + carry >= 10) as i32);\n        index = index + 1;\n    }\n    return carry != 0;\n}\n\n",
      "new": "fn decimal_has_final_carry(left: @borrows *Decimal, right: @borrows *Decimal,\n    left_shift: i32, right_shift: i32, span: i32) bool {\n    // Most-significant decisive digit sum kills or generates outgoing carry.\n    // Equal-nine positions only propagate; original incoming carry is zero.\n    let index: i32 = span;\n    while (index > 0) {\n        index = index - 1;\n        let a: i32 = decimal_digit(left, index - left_shift);\n        let b: i32 = decimal_digit(right, index - right_shift);\n        let sum: i32 = a + b;\n        if (sum > 9) { return true; }\n        if (sum < 9) { return false; }\n    }\n    return false;\n}\n\n"
    },
    {
      "path": "zag-poc/tests/decimal/main.syl",
      "blob": "4b90203e22ce68b7c23e66e17485e11f7740c167",
      "old": "fn main() i32 {\n",
      "new": "// Check exact status and canonical text without weakening the existing fixture.\nfn carry_case(left: @borrows []u8, right: @borrows []u8, cap: i32,\n    subtract: bool, status: i32, expected: @borrows []u8) bool {\n    let baseline: i64 = _zag_allocator_live_bytes();\n    let a: decimal.Decimal = decimal.decimal_parse(left, decimal.decimal_max_digits());\n    let b: decimal.Decimal = decimal.decimal_parse(right, decimal.decimal_max_digits());\n    let ok: bool = a.status == decimal.decimal_ok() && b.status == decimal.decimal_ok();\n    if (subtract) {\n        let result: decimal.Decimal = decimal.decimal_sub(&a, &b, cap);\n        ok = ok && carry_result(&result, status, expected);\n        decimal.decimal_free(&result);\n    } else {\n        let result: decimal.Decimal = decimal.decimal_add(&a, &b, cap);\n        ok = ok && carry_result(&result, status, expected);\n        decimal.decimal_free(&result);\n    }\n    decimal.decimal_free(&b);\n    decimal.decimal_free(&a);\n    return ok && _zag_allocator_live_bytes() == baseline;\n}\n\nfn carry_result(result: @borrows *decimal.Decimal, status: i32,\n    expected: @borrows []u8) bool {\n    if (result.*.status != status) { return false; }\n    if (status == decimal.decimal_ok()) { return text_is(result, expected); }\n    unsafe {\n        let output: *u8 = _zag_malloc(3) as *u8;\n        output[0] = 'a';\n        output[1] = 'b';\n        output[2] = 'c';\n        let wrote: i32 = decimal.decimal_format(result, output[0..3]);\n        let ok: bool = wrote == 0 - status && @strEq(output[0..3], \"abc\") &&\n            decimal.decimal_format_size(result) == 0 - status;\n        _zag_free(output as *i8);\n        return ok;\n    }\n}\n\nfn main() i32 {\n"
    },
    {
      "path": "zag-poc/tests/decimal/main.syl",
      "blob": "4b90203e22ce68b7c23e66e17485e11f7740c167",
      "old": "    errors = errors + check(_zag_allocator_live_bytes() == baseline, \"all decimal storage released\");\n",
      "new": "    errors = errors + check(carry_case(\"9999\", \"1\", 4, false, 2, \"\"), \"all high nine propagates to low carry\");\n    errors = errors + check(carry_case(\"9998\", \"1\", 4, false, 0, \"9999\"), \"all propagate with zero incoming carry\");\n    errors = errors + check(carry_case(\"1209\", \"1101\", 4, false, 0, \"2310\"), \"high kill with low generate\");\n    errors = errors + check(carry_case(\"9000\", \"1000\", 4, false, 2, \"\"), \"high generate with low kill\");\n    errors = errors + check(carry_case(\"9999\", \"0\", 4, false, 0, \"9999\"), \"zero and all nines\");\n    errors = errors + check(carry_case(\"0\", \"9999\", 4, false, 0, \"9999\"), \"zero left and all nines\");\n    errors = errors + check(carry_case(\"1\", \"0.001\", 4, false, 0, \"1.001\"), \"mixed scale high kill\");\n    errors = errors + check(carry_case(\"9.999\", \".001\", 4, false, 2, \"\"), \"mixed scale low carry\");\n    errors = errors + check(carry_case(\"9.998\", \".001\", 4, false, 0, \"9.999\"), \"mixed scale propagate\");\n    errors = errors + check(carry_case(\"-9.998\", \"-.001\", 4, false, 0, \"-9.999\"), \"negative same sign\");\n    errors = errors + check(carry_case(\"-9.999\", \"-.001\", 4, false, 2, \"\"), \"negative overflow\");\n    errors = errors + check(carry_case(\"9.999\", \"-.001\", 4, true, 2, \"\"), \"subtraction effective same positive sign\");\n    errors = errors + check(carry_case(\"-9.999\", \".001\", 4, true, 2, \"\"), \"subtraction effective same negative sign\");\n    errors = errors + check(carry_case(\"9.998\", \"-.001\", 4, true, 0, \"9.999\"), \"subtraction effective sign propagate\");\n    errors = errors + check(carry_case(\"9.999\", \".001\", 4, true, 0, \"9.998\"), \"opposite effective signs\");\n    errors = errors + check(carry_case(\"9.999\", \"-.001\", 4, false, 0, \"9.998\"), \"opposite actual signs\");\n    errors = errors + check(carry_case(\"-9.999\", \"-.001\", 4, true, 0, \"-9.998\"), \"negative difference fallback\");\n    errors = errors + check(carry_case(\"999\", \"1\", 4, false, 0, \"1000\"), \"below cap carry expansion\");\n    errors = errors + check(carry_case(\"9999\", \"1\", 3, false, 2, \"\"), \"span over cap before carry\");\n    errors = errors + check(carry_case(\"1\", \".0001\", 4, false, 2, \"\"), \"alignment over cap before carry\");\n    errors = errors + check(carry_case(\"1\", \"1\", 0, false, 2, \"\"), \"invalid merge limit\");\n    errors = errors + check(carry_case(\"0\", \"-0.000\", 4, false, 0, \"0\"), \"canonical signed zero\");\n    errors = errors + check(carry_case(\"0.001\", \"-.001\", 3, false, 0, \"0\"), \"equal cancellation\");\n    errors = errors + check(_zag_allocator_live_bytes() == baseline, \"all decimal storage released\");\n"
    }
  ],
  "cases": [
    [
      "9999",
      "1",
      4,
      false,
      2,
      "",
      "all high nine propagates to low carry"
    ],
    [
      "9998",
      "1",
      4,
      false,
      0,
      "9999",
      "all propagate with zero incoming carry"
    ],
    [
      "1209",
      "1101",
      4,
      false,
      0,
      "2310",
      "high kill with low generate"
    ],
    [
      "9000",
      "1000",
      4,
      false,
      2,
      "",
      "high generate with low kill"
    ],
    [
      "9999",
      "0",
      4,
      false,
      0,
      "9999",
      "zero and all nines"
    ],
    [
      "0",
      "9999",
      4,
      false,
      0,
      "9999",
      "zero left and all nines"
    ],
    [
      "1",
      "0.001",
      4,
      false,
      0,
      "1.001",
      "mixed scale high kill"
    ],
    [
      "9.999",
      ".001",
      4,
      false,
      2,
      "",
      "mixed scale low carry"
    ],
    [
      "9.998",
      ".001",
      4,
      false,
      0,
      "9.999",
      "mixed scale propagate"
    ],
    [
      "-9.998",
      "-.001",
      4,
      false,
      0,
      "-9.999",
      "negative same sign"
    ],
    [
      "-9.999",
      "-.001",
      4,
      false,
      2,
      "",
      "negative overflow"
    ],
    [
      "9.999",
      "-.001",
      4,
      true,
      2,
      "",
      "subtraction effective same positive sign"
    ],
    [
      "-9.999",
      ".001",
      4,
      true,
      2,
      "",
      "subtraction effective same negative sign"
    ],
    [
      "9.998",
      "-.001",
      4,
      true,
      0,
      "9.999",
      "subtraction effective sign propagate"
    ],
    [
      "9.999",
      ".001",
      4,
      true,
      0,
      "9.998",
      "opposite effective signs"
    ],
    [
      "9.999",
      "-.001",
      4,
      false,
      0,
      "9.998",
      "opposite actual signs"
    ],
    [
      "-9.999",
      "-.001",
      4,
      true,
      0,
      "-9.998",
      "negative difference fallback"
    ],
    [
      "999",
      "1",
      4,
      false,
      0,
      "1000",
      "below cap carry expansion"
    ],
    [
      "9999",
      "1",
      3,
      false,
      2,
      "",
      "span over cap before carry"
    ],
    [
      "1",
      ".0001",
      4,
      false,
      2,
      "",
      "alignment over cap before carry"
    ],
    [
      "1",
      "1",
      0,
      false,
      2,
      "",
      "invalid merge limit"
    ],
    [
      "0",
      "-0.000",
      4,
      false,
      0,
      "0",
      "canonical signed zero"
    ],
    [
      "0.001",
      "-.001",
      3,
      false,
      0,
      "0",
      "equal cancellation"
    ]
  ]
}

```
