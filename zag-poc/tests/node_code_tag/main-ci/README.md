# Scope of the baseline CI result

The [Linux x86-64 job](https://github.com/Sylorlabs/Sylor/actions/runs/52243333119/job/161557646889)
checked out main at `b287e04fe118595f577f877fae29f70bb87a8133`. Its pinned-seed
bootstrap and separate byte-identical, three-generation native fixpoint
passed. This does not verify any attached research overlay, ARM64, a
release artifact, or the 1 GiB cap. The CI launcher reported no available
cgroup and sampled a compiler stage at 3,048,948 KiB RSS.

The job then failed on package inventory ordering and skipped ARM tests
and verified native upload. [inventory-order.patch](inventory-order.patch)
contains the two-row reorder for that exact main tree, **not applied to
the older research branch's .zag fixture inventory**. In an external
main-tree copy the original inventory rejected; the exact reordered
inventory passed, as did all 21 resolver unit assertions. The rest of
that focused local test reached the 120-second bound. This is a verified
ordering repair, not a full green release or test result.
