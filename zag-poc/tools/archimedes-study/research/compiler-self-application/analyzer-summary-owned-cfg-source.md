# Distinct strict self-host blocker: analyzer summary owned strings (source-only)

Pinned actual Sylorlabs/Sylor codex/sylor-2027 5b21a3ecea0383cf29975bc40b6682ef6b163134, tree b7a232a287aea962a255edc361807ba765d51f7d. No native build, execution, source write, remote mutation, previous strict retry, default change, or new qualification evidence.

## No duplicate prior Mac-import leak work

Origin actual diagnostic-borrowed-parts-v2-source.md blob87ac72bc1888eacc706b45b9a27c9d163d9d9e4b and diagnostic-edition2027-ownership-local-v3-source.md bloba97319761ca7ae5db99b05dd409264605dae1fe1 target the SAME znc_validate_macos_imports line565/573 as the first earlier 427-warning report. V2 uses exact one-allocation manual borrowed copies but edition2027 ownership is unqualified; V3 chooses guarded precomposed literal plus actual concat/explicit releases, reviewed inactive. Both already cover that site. Do not repeat, activate, or port V2 around the 2027 authority gate. Origin diagnostic-composition-census-source.md blob001b1c4b6a2585b755d43318bbb68c7e7c510bd1 independently enumerates the stable tree patterns and separately proposes central wrapper release; specifically holds line2841 because the separate owned numerical formatting result `n` (line2836) leaks across both branches. The following computes a distinct, locally complete correction for that held control flow only; not a new global transformation and no central wrapper change.

## Actual source and native ownership

- Current unchanged znc.syl blob790dce7459d2764ae3909925b01fca01c733396b, L2820–2843: analysis is enabled by default; `run_analysis` unchanged; if issues>0 it allocates n from _zag_i64_to_str, builds two nested concatenations (inner count+ending and outer suffix) on both strict and ordinary paths, calls znc_eprintln then returns 1 only for strict. The original strict branch returns without freeing n, ordinary continuation also never frees n. L5411–5429 known borrowed static command then separate fresh prefix concat via znc_label and synchronous eprintln; no cleanup in wrapper. Four genuinely owned string buffers on each successful-print path, none released by that path. Zero issues/analysis disabled produce no summary allocation. This is source-derived ownership, not actual dynamic count.
- Analyzer analyze.syl blobed4ec18b9b7e0f129d9623d09563854183f1d56f L83–109 strict string acquires/releases, L294–310 no handoff to unmatched consumer, L416–430 bound unreleased result L0010, L807–852 unbound concat L0012. Prior exact strict refusal still 387 L0012/18 L0010/427 total findings; we do not have the individual raw current summary warning rows, so cannot state an exact reduction in warning count. No global consumer declaration or allow/suppression; preserve every unrelated diagnostic and original exit logic.
- Native x86 ncodegen.syl bloba176bb7e925302a13c2841138d3615a11028f22e L10229–10310 integer formatter allocates owned data, L10151–10183 concat allocates fresh data and copies both inputs synchronously, L5528–5545 and L10120–10149 eprintln writes borrowed whole bytes followed by separate newline and returns, L5174–5187 releases data from known owned string. ARM acodegen.syl blobdb54a49e5e47ffb817eb849e9faf27d185fb0a3f L5406–5416/L9371–9396 uses fresh formatter allocation, L5551–5562/L9636–9670 fresh independent concat copies, L5447–5462 same payload then newline borrowed output, L5232–5243 releases owned data. Existing typed.syl bloba541476efef1d759069cc8b29e371f9b3126d787 L3839 recognizes both acquisitions, L3910–3914 release, L4038–4064 direct native concat and print nonretaining authority. No raw memcpy, new intrinsic/retention contract or borrowed/unrelated release.
- Shared path selects immutable ending based on the same strict flag sampled once after actual integer formatting, preserving original query/data evaluation order; same dynamic znc_command() value and exact original string association, separate newline, strict return1 only after print, normal return0, disabled and zero-issue paths unchanged. Each known fresh owner released exactly once after last synchronous copy/print; command and ending borrowed literals never freed. Freeing temporaries earlier changes allocator lifetime deliberately, no altered allocation count/copy claim, no unsupported OOM/partial-write/interleaving or address-observability promise. This is one source correction, no complete strict self-host promise.

## Exact one-file substitution, in-memory reconstruction only

Path `zag-poc/selfhost/native/znc.syl`, original unique anchor (470B SHA343e773396d555324bdf79f657c716d0d4f85a63482badc2ad77840b60adacc9). Pre468751B SHA78e8c810a3589bf10594e5bdd0970f3662f5fea22c740ff9813c92406e1d8bef. Original exact:

```sylor
    if (issues > 0) {
        let n: []u8 = _zag_i64_to_str(issues as i64);
        if (has_flag("--analyze-strict") == 1) {
            znc_eprintln(_zag_str_concat(": analyzer found ", _zag_str_concat(n, " issue(s) — build FAILED (--analyze-strict)")));
            return 1;
        }
        znc_eprintln(_zag_str_concat(": analyzer found ", _zag_str_concat(n, " issue(s) (warnings above; use --analyze-strict to fail the build, --no-analyze to silence)")));
    }
```

Replace exactly once with below (811B SHA758b83ec79bd7ff4c3e7dfb0609c6f4bec25c82d60aa17b071463384ab28f7ff). No other change, no trailing LF included in either literal substitution:

```sylor
    if (issues > 0) {
        let n: []u8 = _zag_i64_to_str(issues as i64);
        let strict_mode: i32 = has_flag("--analyze-strict");
        let ending: []u8 = " issue(s) (warnings above; use --analyze-strict to fail the build, --no-analyze to silence)";
        if (strict_mode == 1) {
            ending = " issue(s) — build FAILED (--analyze-strict)";
        }
        let count_tail: []u8 = _zag_str_concat(n, ending);
        _zag_str_free(n);
        let suffix: []u8 = _zag_str_concat(": analyzer found ", count_tail);
        _zag_str_free(count_tail);
        let command: []u8 = znc_command();
        let whole: []u8 = _zag_str_concat(command, suffix);
        _zag_str_free(suffix);
        _zag_eprintln(whole);
        _zag_str_free(whole);
        if (strict_mode == 1) { return 1; }
    }
```

Post469092B SHA8f25aff75f5d5ffc70b32028f4effa87c8a4caa422d5ca073d9d41c4ec4055d6. Unique preimage matched, original gone, one postimage. No active source or repository edit.

## Exact independent fixture, no execution or registration yet

This tiny ordinary fixture copies the resulting local control flow, with strict_mode supplied as a synthetic argument instead of CLI inspection. It is not the actual compiler driver and cannot prove the full self-build. No imports, real application, security policy or account. Fixture1132B SHA c1af4c9f7037baa2f19c771b56c48939a02e3717fd424930180d4834965703d7. Exact LF source, final newline included:

```sylor
// Source-only isolated summary ownership fixture; no compiler policy change.
fn znc_command() []u8 { return "archimedes"; }
fn summary_fixture(issues: i32, strict_mode: i32) i32 {
    if (issues > 0) {
        let n: []u8 = _zag_i64_to_str(issues as i64);
        let ending: []u8 = " issue(s) (warnings above; use --analyze-strict to fail the build, --no-analyze to silence)";
        if (strict_mode == 1) {
            ending = " issue(s) — build FAILED (--analyze-strict)";
        }
        let count_tail: []u8 = _zag_str_concat(n, ending);
        _zag_str_free(n);
        let suffix: []u8 = _zag_str_concat(": analyzer found ", count_tail);
        _zag_str_free(count_tail);
        let command: []u8 = znc_command();
        let whole: []u8 = _zag_str_concat(command, suffix);
        _zag_str_free(suffix);
        _zag_eprintln(whole);
        _zag_str_free(whole);
        if (strict_mode == 1) { return 1; }
    }
    return 0;
}
fn main() i32 {
    if (summary_fixture(0, 1) != 0) { return 2; }
    if (summary_fixture(1, 0) != 0) { return 3; }
    if (summary_fixture(427, 1) != 1) { return 4; }
    return 0;
}
```

Expected fixture exit0, empty stdout; exact intended stderr196B SHA55b0e52f9bd55023391fe9a2aa612d0b9aff7e85ee5630c77915da8b6a823650, line breaks LF including final:

```text
archimedes: analyzer found 1 issue(s) (warnings above; use --analyze-strict to fail the build, --no-analyze to silence)
archimedes: analyzer found 427 issue(s) — build FAILED (--analyze-strict)
```

Negative A: remove only exact one line `        _zag_str_free(n);\n` (26 ASCII bytes) from the positive fixture, preserving all other branches/output and other releases. Negative1106B SHA7af8fc84fbeacdb2fad99f3cedce4deef039a5a9470239c1df7bf2596d8a9226. With copied original edition2026 manifest and unchanged --analyze-strict, expect actual warning[L0010] identifying bound `n` from _zag_i64_to_str as never released/returned, exit1 and no artifact. L416–430/294–310 establish expected diagnosis; do not count an unrelated early failure as pass. No runtime of negative. This regression would fail if formatting owner accidentally leaked while other temporaries remained correct.
Negative B: current existing tests/concat_ownership/nested.syl exact126B SHA bc35e63c112dd669ba8072244f88870a53bf29b6d5ac7131a472e25b8385a585 blob27b31b9427e6e5667c6d4154f873ba4889c121f3, source:
```sylor
fn main() i32 {
    let copy: []u8 = _zag_str_concat(_zag_str_concat("a", ""), "b");
    _zag_str_free(copy);
    return 0;
}
```
Actual standard run_concat_ownership.sh blob5beb35132ef57f81a13821f946878d0f54a640e2 explicitly tests warning[L0012] under --analyze-strict, exit1 and absent artifact for this input in its separate 2027 suite. Keep that test unmodified. A separate identical-source 2026 synthetic control in the original strict fixture root may also observe L0012; don't relabel it the actual 2027 suite or suppress owner checks. Existing positive/negative fixture commands in standard tests/run_analyzer.sh blob3c7e8a9ce154985aa50b32d449aea4074c9962c8 establish strict fail and normal no-warning patterns; no weakening.

Future first ordinary fixture gate only when normally authorized: exact retained G0 source/host from prior current strict baseline note, original copied manifest, same strict x86-64 command, fresh isolated paths and existing bounded process policy. Clean positive strict compile before actual tiny runtime; verify exact streams/exit plus matching allocation/free identities if legitimate observation available. Keep negative refusals exact; no run of refused artifact, no bypass or retry of prior held full strict candidate. Independent source review and actual matching compiler image admission are separately required. This patch cannot resolve all 427 findings. Compare subsequent full-source strict diagnostic content/order excluding only demonstrated corrected sites, keep all remaining findings. No performance claim.

Distinct later source priority once this one is independently accepted: analyzer's own az_warn_location L240–249 allocates nested header, numeric source location, optionally overwrites owned location on column>0, and unbound note/hint assembly for each emitted warning; az_warn_excerpt L219–238 creates unbound concatenation per excerpt line. This is a higher repetitive work/lifetime candidate than one summary. Do not generalize or edit those paths yet; inspect exact control-flow identity and preserve each output write/borrow separately before any candidate.

No new compiler or generated artifact. All stated expected outcomes and count reductions are predictions/source proof only.

