#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
C="$D/controls"
driver="$D/layout-toggle-driver"
for f in nested aligned-child growing-prefix two-ordinals repeated-child alias-generic repr direct; do
    src="$C/$f.syl"; if [[ "$f" == alias-generic ]]; then src="$D/zag-poc/tests/module_alias_generic/main.syl"; fi
    for mode in base memo; do
        "$driver" "$src" "$C/$f.$mode" "$mode" >"$C/$f.$mode.stdout" 2>"$C/$f.$mode.stderr"
        test ! -s "$C/$f.$mode.stderr"
        rc=0; "$C/$f.$mode" || rc=$?
        case "$f" in nested|aligned-child|growing-prefix|repr) test "$rc" = 0;; *) test "$rc" = 42;; esac
    done
    cmp "$C/$f.base" "$C/$f.memo"; cmp "$C/$f.base.stdout" "$C/$f.memo.stdout"
    cmp "$C/$f.prior" "$C/$f.base"
    printf '%s %s %s\n' "$f" "$(sha256sum "$C/$f.base" | cut -d' ' -f1)" "$(tr '\n' ' ' < "$C/$f.base.stdout")"
done
for mode in base memo; do
    rc=0
    "$driver" "$C/missing.syl" "$C/missing.$mode" "$mode" >"$C/missing.$mode.stdout" 2>"$C/missing.$mode.stderr" || rc=$?
    test "$rc" = 6; test ! -e "$C/missing.$mode"
done
cmp "$C/missing.base.stdout" "$C/missing.memo.stdout"
cmp "$C/missing.base.stderr" "$C/missing.memo.stderr"
echo 'missing field rejected identically with no ELF'
rc=0
timeout 8 "$driver" "$C/cycle.syl" "$C/cycle.memo" memo >"$C/cycle.stdout" 2>"$C/cycle.stderr" || rc=$?
test "$rc" != 0 && test "$rc" != 124 && test ! -e "$C/cycle.memo"
if grep -Fq 'cycle in ordinary by-value layout prefix' "$C/cycle.stderr"; then
    echo 'memo-specific by-value cycle refusal witnessed'
else
    echo "cycle refused before or outside memo (status $rc)"
    cat "$C/cycle.stdout" "$C/cycle.stderr"
fi
