# Reuse an unquoted CSV fact across parser and encoder

This narrow research fixture uses the actual bounded parser and canonical
encoder at Sylor b287e04. **Stock** calls them unchanged. The other four
paths occur in the same ordinary strict native ELF: owned/borrowed payload
times rescan/reuse, using one tagged metadata representation. Thus the owned
rescan and owned reuse results isolate skipping the encoder classification
loop, independently of the prior borrowed-field copy result.

The exact parser's **successful unquoted** branch terminates before comma,
CR or LF, and refuses an interior literal quote. It proves the unchanged cell
has none of the four bytes that canonical encoding checks. A successfully
produced final empty cell is trivially clean. Quote-decoded cells never get
the fact, even when their decoded bytes happen to require no quotes. The
fact is not the ownership tag: the owned test copies the bytes and carries
the fact, while the borrowed one retains the original input. Rejecting whole
tables prevents partial malformed fields from substituting a successful
result. For this fixture, the generator matches pinned bodies and keeps
the original cap checks, byte appends, doubled quotes and CRLF/LF control.
It skips only the quote classification loop when permitted.

The scope is an explicitly private parse-to-encode lifetime. Mutable or
escaping fields, table writes, or writable aliases into borrowed backing
bytes need independently justified invalidation or ordinary rescan. No
public library API, compiler borrow guarantee, general interprocedural proof,
or runtime/default behavior is claimed. Provenance gives the unchanged
value permission, never blanket permission by view/owned type. Extra
metadata, calls/branches and byte appends still cost something; the
four-way fixture makes no performance or peak memory claim.

## Exact observations

* **1,334 native executions**: 254 input/cap/line-ending combinations
  across stock and all four modes; 60 actual native reparse→canonical
  encode checks; and four same-input mutation paths. Exact byte checks
  cover NUL/FF, malformed and limit failures, ignored invalid newline mode,
  caps including one byte short and exact, and quoted/doubled/embedded-newline
  fixtures preserved from the checked-in Script CSV test. The test does not
  run the full Script program.
* Counters are **logical classification-loop iterations** emitted into the
  native diagnostic output. For 192 unquoted 64-byte fields, both rescan
  arms visit 12,288 items and both reuse arms visit zero, while each emits
  12,479 output bytes. Mixed input visits 12,000→5,856. Gratuitously quoted
  input remains 12→12 because the narrow fact is not granted there. These
  counters are not memory traffic, retired instructions, hardware events,
  or elapsed time. The unchanged stock arm has no diagnostic counters and
  prints sentinel -1 values.
* Owned-cell mutation on input **abc,d** writes a quote at the second byte.
  Stock and the explicit invalidation path serialize **"a""c",d**; checked
  reuse rescans only the 3 invalidated bytes and skips the unchanged d.
  Deliberately bypassing the invalidation emits malformed **a"c,d** with
  success status, so checking only parse or encode success would miss the
  defect. That mutant is restricted by the test to exactly the known owned
  field. It is not substitutable behavior.
* Some stock outputs lose a final one-empty-cell row when parsed again
  (for example a lone blank line canonically becomes an empty byte string).
  The exact encoder bytes are preserved even for those cases; the oracle
  explicitly allows the existing non-injective representation rather than
  claiming every parse/encode pair is invertible. Stable tested inputs
  re-encode identically in all five native modes.

The first focused attempt copied a lifetime annotation from the std source
onto the new scratch helper. The edition-2026 seed rejected the new helper
with E0204. The successful version removes that annotation only on the new
fixture helper; stock CSV remains byte-identical. Passing the ordinary
strict build and fixtures is not an edition-2027 ownership proof.

## Reproduce from this directory

~~~sh
python3 -B build.py "$PIN" "$NEW_EXTERNAL_WORK" --cpu 2
python3 -B verify.py "$PIN" "$NEW_EXTERNAL_WORK" --cpu 2 > replay.json
gzip -dc verification.json.gz | cmp - replay.json
~~~

The inputs are the clean Sylor b287e04 source and its pinned Linux x86-64
seed. The build verifies and copies the retained CSV/list/runtime/manifest
bytes into isolated scratch. No full compiler build or timing is needed.
No executable, absolute path or raw private record is part of this package.
