# Reduced-width exact arithmetic model receipt

Executed 2027-01-02 on an independent JavaScript BigInt mathematical model against the inert biased-prefix certificate research at 5aec35347f7856f9667e9aaaed4130286520a177.

This is a **bounded model correctness observation**, not a native Sylor compiler run, benchmark, or proof of strict product acceptance. For signed widths 4, 5 and 6, enumerate all representable first/last bounds, nonzero integer steps in [-8,8], and all representable initial seeds. The last bound is inclusive for the model. Each counted range is a test configuration, not necessarily a distinct sequence. A direct sequential BigInt oracle rejects the first signed intermediate outside [L,H]. Independently, the analytic control sums the two monotonic sign segments, computes full prefix extrema, requires each signed magnitude and the complete span to fit the unsigned width, and tests the biased seed interval. For admitted rows, also compare the resulting exact accumulator. The narrower legacy-magnitude column models just its signed-magnitude restriction, not every actual compiler admission rule.

| Signed bits | Range configurations | Seed/configurations | Sequential safe | Certificate safe | Safe rejected by narrower magnitude model | Mismatches |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 2176 | 34816 | 21024 | 21024 | 2739 | 0 |
| 5 | 8448 | 270336 | 125230 | 125230 | 24402 | 0 |
| 6 | 33280 | 2129920 | 636154 | 636154 | 147590 | 0 |

Total: 2,435,072 seed/configurations, 782,408 safe in both methods, zero mismatches. The standalone signed-magnitude restriction excludes 174,731 safe model configurations. An independent, separately implemented BigInt enumeration also verified each prefix extremum, count and delta with the same per-width counts and zero mismatches. The inclusive model uses the actual aligned final term, not the bound itself, in the sign-segment sum. Its mathematical stride domain includes +8 at width 4, which is not representable as a signed 4-bit value; this deliberately tests the accumulator-state certificate, not every intermediate instruction or compiler literal rule. The actual compiler uses a separate half-open range and 18-digit source gate. No native speed or full 64-bit exhaustive claim follows. This uses unbounded BigInt for the independent mathematical reference; actual constant-width arithmetic and strict compiler behavior require the previously described separately reviewed gates.

Reproduction code (same mathematical enumeration and comparisons; no external files or dependencies):

```js
const results = [];
for (const bits of [4, 5, 6]) {
  const L = -(1n << BigInt(bits - 1)), H = (1n << BigInt(bits - 1)) - 1n, W = H - L;
  let ranges = 0, cases = 0, safe = 0, certified = 0, legacyMiss = 0, wideRejected = 0, mismatch = 0;
  for (let first = L; first <= H; first++) for (let last = L; last <= H; last++) for (let step = -8n; step <= 8n; step++) {
    if (step === 0n) continue;
    if ((step > 0n && first > last) || (step < 0n && first < last)) continue;
    const n = (last - first) / step + 1n;
    if (n <= 0n) continue;
    ranges++;
    let split;
    if (step > 0n) split = first < 0n ? (-first + step - 1n) / step : 0n;
    else split = first > 0n ? (first + (-step) - 1n) / (-step) : 0n;
    if (split > n) split = n;
    const count2 = n - split;
    const sumSeg = (start, count) => count === 0n ? 0n : count * (2n * start + (count - 1n) * step) / 2n;
    const s1 = sumSeg(first, split), s2 = sumSeg(first + split * step, count2), delta = s1 + s2;
    const min = s1 < 0n ? (s1 < delta ? s1 : delta) : (delta < 0n ? delta : 0n);
    const max = s1 > 0n ? (s1 > delta ? s1 : delta) : (delta > 0n ? delta : 0n);
    const P = max, N = -min;
    const fitsMagnitude = (s1 < 0n ? -s1 : s1) <= W && (s2 < 0n ? -s2 : s2) <= W && N <= W && P <= W && N <= W - P;
    if (!fitsMagnitude) wideRejected++;
    const legacyMagnitude = (s1 < 0n ? -s1 : s1) <= H && (s2 < 0n ? -s2 : s2) <= H;
    for (let seed = L; seed <= H; seed++) {
      cases++;
      let a = seed, ok = true;
      for (let i = 0n; i < n; i++) {
        a += first + i * step;
        if (a < L || a > H) { ok = false; break; }
      }
      const u = seed - L, cert = fitsMagnitude && u >= N && u <= W - P;
      if (ok) safe++;
      if (cert) certified++;
      if (ok && !legacyMagnitude) legacyMiss++;
      if (ok !== cert || (cert && a !== seed + delta)) mismatch++;
    }
  }
  results.push({bits, ranges, cases, safe, certified, legacyMagnitudeMissedSafeCases: legacyMiss, wideRangesRejected: wideRejected, mismatches: mismatch});
}
console.log(JSON.stringify(results));
```

Observed results:
```json
[
  {
    "bits": 4,
    "ranges": 2176,
    "cases": 34816,
    "safe": 21024,
    "certified": 21024,
    "legacyMagnitudeMissedSafeCases": 2739,
    "wideRangesRejected": 165,
    "mismatches": 0
  },
  {
    "bits": 5,
    "ranges": 8448,
    "cases": 270336,
    "safe": 125230,
    "certified": 125230,
    "legacyMagnitudeMissedSafeCases": 24402,
    "wideRangesRejected": 1641,
    "mismatches": 0
  },
  {
    "bits": 6,
    "ranges": 33280,
    "cases": 2129920,
    "safe": 636154,
    "certified": 636154,
    "legacyMagnitudeMissedSafeCases": 147590,
    "wideRangesRejected": 14166,
    "mismatches": 0
  }
]
```
