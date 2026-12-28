# Fail closed when the requested transform cannot be consumed

This is a candidate patch to the native backend at Sylor pin
`b287e04fe118595f577f877fae29f70bb87a8133`, not a change applied to the
compiler on this research branch. The compiled model copies the exact patched
router and both entry wrappers verbatim. It stubs subset eligibility and both
lowerers. A write sentinel shows whether the wrong bridge ran.

```sh
bash replay.sh /path/to/pinned/Sylor /path/to/pinned/Sylor/zag-poc/znc
```

All 512 combinations of checked/ordinary publication versus diagnostic view,
authority validity, transform count (0/1), subset support, and native mode
gates pass. Changing the publishing wrapper to diagnostic behavior fails.
There is one subset gate and one legacy fallback. The explicit selection now
refuses before reaching AST lowering; ordinary ineligible code still falls
back, and diagnostic view can still show why it did.

`zir_publish_consumption_probe.syl` is the separate full-backend witness. Copy
it beside `ncodegen.syl` on a scratch checkout of the pin with `route.patch`
applied. The historical seed's bounded attempt at this target reached the
180-second timeout with no diagnostic or binary. No rebuilt CLI, real-backend
success, or default rollout is claimed. A working current compiler can run
this test next: expect the stock and diagnostic ELFs byte-identical and all
three emitted ELFs to exit 42, with exactly one refusal diagnostic and no
instructions or partially written data returned for the denied route.
