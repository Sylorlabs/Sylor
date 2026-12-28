# Native generic `len` sharing: phase-zero test, not a transformation

Pin: Sylor `b287e04fe118595f577f877fae29f70bb87a8133`. The seed,
ordinary x86 backend, relevant ISA, `std/list.syl` provider, and existing
focused checked-IR / ordinary AST bridge driver are SHA-256 pinned
in `prepare.py`. Nothing in an existing checkout is edited. This is not a
full CLI build, whole compiler win, or validated body sharing.

Static hypotheses from explicit lexical call sites in existing oracle
source closures (not actual lowering counts):

| Corpus | Files | Explicit len occurrences / distinct T |
| --- | ---: | ---: |
| Parser | 14 | 92 / 8 |
| ARM optimizer | 6 | 22 / 2 |
| x86 | 6 | 1 / 1 |
| ARM encoder | 6 | 0 / 0 |

The first actual experiment has one focus driver. The observer is gated by
the compiler process's environment. It counts and identifies actual
generic clones before specialization lowering, actual stock fixpoint
body scans, and actual AST bridge body-lowering invocations and emitted
instruction records. It only considers unqualified `len` from the exact
loaded provider; qualified/shadow/malformed or unresolved names are
outside the claim. Source provider bytes are checked independently.
A new-case count must be independently justified before the reporter
will accept it. Do not use a separately compiled new optimization in this
trial. This harness does not try to count full AST allocations with only
a top-level block length.

Reproduction after explicitly choosing a driver build:

    D=/path/to/this/dropin
    P=/path/to/pinned/checkout/zag-poc
    O=/path/to/new/scratch/overlay
    E=/path/to/new/scratch/evidence
    mkdir -p "$E"
    python3 -B "$D/prepare.py" "$P" "$O"
    cp "$D/len-three.syl" "$O/tests/research_len_three.syl"
    cd "$O"
    ./znc selfhost/native/research_len_shadow.syl --no-analyze --no-zagd --no-foreground-cache -o "$E/len-shadow"
    env -u SYLOR_LEN_SHADOW "$E/len-shadow" "$O/tests/research_len_three.syl" "$E/plain.elf" >"$E/plain.route" 2>"$E/plain.err"
    SYLOR_LEN_SHADOW=1 "$E/len-shadow" "$O/tests/research_len_three.syl" "$E/trace.elf" >"$E/trace.route" 2>"$E/trace.log"
    cmp "$E/plain.route" "$E/trace.route"
    test ! -s "$E/plain.err"
    python3 -B "$D/report.py" "$E/trace.log" "$E/trace.route" "$E/plain.elf" "$E/trace.elf" "$O/std/list.syl" "$O" "$D/empty.stdout" --expected 3 --exit 42

The input constructs independent headers and expects lengths 1, 2, 1
encoded as 121; all passing executables exit 42 with empty stdout and
stderr. `report.py` checks exact ELF equality including headers and data,
executes both outputs against that independent oracle, and accepts
pre-pass identical bodies only by normalizing definition-order ordinals
on **local** labels; relocations/calls/unknown instructions fail closed.
It does not assert that two symbols may share an address. ELF parity is
between the exact same focused driver with tracing off/on, not a claim
that focused output always matches stock ordinary CLI bytes.

For useful non-synthetic holdouts, run exact known parser frontend and
ARM optimizer source closures from the existing source oracle, with
their independently validated runtime outputs, plus the x86 one-variant
holdout. Verify source/closure pins, witness the actual route and
instantiations; if observed counts disagree with the lexical estimate,
record the discrepancy rather than accepting an unverified count.

Before any stage-two lowering change, verify same ABI, size/alignment,
ordinary (not C/packed) layout, field offset/width, signed i32 output,
distinct nominal signatures and unchanged ownership checks. Refuse
address-taken or ambiguous aliases, visible symbol identity, typed effects,
debug/hot/relocatable modes, shadowing, and mode/cache ambiguity.
Keep cache disabled for measurement rather than letting modes share
a machine key. The std/list `free` hypothesis is **not instrumented or
admitted**; it needs separate drop/ownership/release-edge proof.

A fresh overlay/pin dry run and synthetic reporter local-label/refusal
checks have been executed; the new Sylor observer has not been compiled.

## Verified ordinary-CLI shape falsifier

The pinned checked-in CLI compiled the regular `len-three.syl` fixture
under `--strict --no-cache --no-zagd`; its emitted x86-64 ELF exited 42.
From the ELF's startup call, `inspect_fixture.py` follows main through
its 13 direct calls and identifies the 8th–10th calls, the three source
`len` requests after three constructor and four push calls. It confirms
three different entries. The ordinary `len[u8]` and `len[i64]` bodies
are exactly equal (83 bytes), including complete return, but `len[i32]`
is 121 bytes and reads into EAX with signed normalization where the
other two use RAX. See `fixture-machine.json` for exact addresses and
hashes. Reproduce before the observer build with:

    cd "$O"
    ./znc tests/research_len_three.syl --strict --no-cache --no-zagd -o "$E/ordinary-len-three.elf"
    python3 -B "$D/inspect_fixture.py" "$E/ordinary-len-three.elf"

This falsifies merging all three on shared field names/offset or equal
source result type. There is a real two-member duplicate machine-body
class in this fixture, not evidence yet about the mechanism causing the
i32 width difference, actual pre-pass compiler work saved, address safety,
or how often the case recurs in real compiler units.
