# Isolating per-byte append in the fused plan

One ordinary seed-built Sylor image exposes both the prior scalar append
and the exact guarded bulk append. The fresh timed driver strips diagnostic
counter increments only, retains alias/extent proof gates, adds the branch
to the same caller, and leaves parser, row semantics and checksum untouched.
The GCC baseline images remain the same as the original warm comparison.
All 5,796 final-image exact byte/status checks against an independent oracle
passed; it also checked each timed receipt's status, length and checksum.
The separate correctness image includes growth and guard-page witnesses
and was independently replayed byte-for-byte.

On the 558,888-byte mixed CSV, median paired thread-CPU bulk/scalar was
0.667 (~33% less CPU; 9/11 pairs, ninth ordered ratio 0.898). The bulk arm
median was 12.85 ms. Optimized C and C++ with the same fused algorithm were
still 4.85x and 4.39x faster respectively by same-campaign paired ratios.
Do not infer the change in cross-language ratios versus the older campaign
solely from this append change: use paired Sylor A/B inside this campaign.
The scope is warmed transform, status/full digest and release, not startup,
file I/O or sustained streaming. One transform per process on the mixed case.
Same pinned AMD EPYC 9V74 core (CPU 2), randomized role order, 11 pairs,
This suite contains 8x11x7 = 616 timed receipts.
No A/A lane in this isolation; no default adoption.

The late-valid/output-cap median ratio was 1.097 (3/11 wins) and its upper
order statistic was 1.382. Empty/tiny/fault cases do not establish a locked
non-regression floor either. Therefore keep the existing selection:
the large win does not buy permission to make a protected case worse.
Do not generalize this to unrelated buffers or overlapping copies. Bulk
uses existing native SSE2 copy and does not change the back end.

Run `bash replay-clock.sh /path/to/pinned/Sylor/zag-poc /new/work 2`.
The correct-scope non-timed replay is in README.md. Timing is host-sensitive.
