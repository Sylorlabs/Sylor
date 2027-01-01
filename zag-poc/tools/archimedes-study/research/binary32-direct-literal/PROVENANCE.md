NEW independent source-only candidate, not restoration of erased prior patch.
Origin: 768af7d24da6fb2282701101172373f09bc0f145
Scope: explicit literal as f32 and directly signed literal as f32, AST x86/ARM edition 2027 only. Preserves f64 and nested explicit f64->f32 routes. No contextual conversion; no standard default promotion.
git apply --check passed against recovered clean origin.
Oracle: 5663 independent exact-rational vs prefix-model comparisons and widened-carrier comparisons passed. This describes the initial source-only checkpoint; subsequent stage1/native validation is recorded in VERIFIED-EVIDENCE.txt.
Patch SHA256 61cd29a04710de8a57bba60aae4151337c70e1dbb8a6a9051ff0639f1e4331a9
Oracle SHA256 f7cd77df1d11dff16d4fecb4b71e427677d19bf8d5459eda5150c57681dcc859
Original generator before portable-path adaptation SHA256 e31b492c9ed557f02a6560a0590d85c481b95005db9182fa8535743a06998bd0
Proof: any positive f32 rounding midpoint is m*2^k with m<=2^25-1 and k>=-150. Decimal midpoint coefficient <=113 significant digits. Truncation to 128 significant digits cannot cross a midpoint, tail sticky disambiguates equality. Zero and infinity thresholds included.
