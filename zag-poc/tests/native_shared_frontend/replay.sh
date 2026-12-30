#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); e=$(realpath -m "$2")
oracle="$here/../node_code_tag/oracle"
python "$oracle/prepare.py" "$pin" "$e"
python "$here/prepare_shared.py" "$e"
cp -r "$here/fixtures/." "$e/fixtures/"
python "$here/fixtures_bytes.py" "$e/fixtures"
for mode in trace timed; do
 rm "$e/$mode/sylor.mod"
 (cd "$e/$mode"; timeout -k 5 300 taskset -c 0 "$pin/znc" build selfhost/research_parser_frontend.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$e/$mode-probe")
done
cp -a "$e/timed" "$e/count"
python - "$e" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1])/'count/selfhost/lex.syl';s=p.read_text();needle='fn lex(src: []u8) ArrayList[Token] {'
assert s.count(needle)==1;s=s.replace(needle,needle+'\n    _zag_eprintln(_zag_str_concat("LEX|",_zag_i64_to_str(src.len as i64)));');p.write_text(s)
PY
(cd "$e/count"; timeout -k 5 300 taskset -c 0 "$pin/znc" build selfhost/research_parser_frontend.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$e/count-probe")
cp "$here/mutation_handoff.syl" "$e/timed/selfhost/"
(cd "$e/timed"; timeout -k 5 300 taskset -c 0 "$pin/znc" build selfhost/mutation_handoff.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$e/mutation-probe")
for mode in off on; do "$e/mutation-probe" "$mode" dummy > "$e/mutation-$mode.out";cmp "$e/mutation-$mode.out" "$here/mutation-$mode.out";done
taskset -c 0 python "$here/count.py" "$e" "$pin" > "$e/lex-counts.json"
taskset -c 0 python "$here/verify.py" "$e" "$pin" "$oracle" > "$e/verification.json"
taskset -c 0 python "$here/measure.py" "$e" "$pin" > "$e/timing.json"
python - "$e/fixtures" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);(p/'late.syl').write_text(('// large ordinary prefix with f" lookalikes\n'*5000)+(p/'nested.syl').read_text())
PY
taskset -c 0 python "$here/late_measure.py" "$e" "$pin" > "$e/late-timing.json"
for role in off on; do "$e/count-probe" "$role" "$e/fixtures/late.syl" > "$e/late-$role.out" 2> "$e/late-$role.err"; done
cmp "$e/late-off.out" "$e/late-on.out";cmp "$e/late-off.err" "$e/late-on.err"
