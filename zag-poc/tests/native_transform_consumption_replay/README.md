# Native transform admission is not consumption

Replay on Linux x86-64:

```sh
python3 -B replay.py /path/to/pinned/zag-poc/znc | cmp - observed.json
```

The script accepts only the tracked Linux seed at source pin
`b287e04fe118595f577f877fae29f70bb87a8133`. It is not a fresh bootstrap.
It uses explicit `build` because this historical seed's implicit transform
command router recognizes the old extension. There is no timing claim.

- The checked add directly lowers to a different native ELF, returns the same
  result, and cuts 230 to 198 bytes of main code, in this fixture only.
- Calling a live i64 helper keeps the same valid i32 rewrite but sends the
  whole module through the AST bridge. Verifier admission is reported, but
  the view reports no consumption. Explicit build still succeeds and the ELF
  is byte-identical to stock.
- A program with no add is refused by the explicitly requested rule and
  produces no artifact; stock still builds normally.

This distinguishes three outcomes before adding a synthesizer: source checked,
backend consumed, and ordinary fallback. The next regression should require
explicit builds to refuse before publishing when the selection cannot be
consumed. Ordinary builds must continue to fall back. Native view can retain
the explanatory non-consumption report. Source and candidate identities must
stay associated with the exact produced ELF before any performance scoring.
