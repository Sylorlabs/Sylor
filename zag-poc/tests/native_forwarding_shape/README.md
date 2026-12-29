# Select copy-free returns by source shape, not function names

Build the focused pinned native driver and compile closed fixtures with the
experiment off/on: `bash replay.sh <pinned zag-poc> <evidence.json>`.
The actual parser, native lowerer, encoder and ELF writer run. There are
no post-build ELF edits and no production default change.

This extends the call-local destination request in native_forwarding_codegen
with a structural check at the native declaration/statement seam:
- the actual return expression belongs to a unique, private, ordinary
  single-return wrapper; only a plain direct native call can use the request;
- the uniquely named provider is a private, non-generic scalar-input function
  with exactly one return of the same ordinary struct;
- the struct has only i32/i64 fields and no alternate enum/union layout;
  the provider initializes every field exactly once using only an exact-width
  formal or a bounded decimal literal; no pointer reads, calls or arithmetic;
- argument values are placed before the destination load, and the old copy
  remains unless actual native call lowering consumes the request.

The fixtures are deliberately closed; this is **not** general proof that a
private wrapper's address cannot escape or that every caller supplies an
unobservable destination. The experiment still does not authorize arbitrary
sources or foreign/object output. It also does not establish real name/type
binding for all language constructs, symbol aliases or later emission paths.
The code uses actual native declarations and return expression identity for
these fixtures; ahead-of-time production admission needs an independent
whole-unit use/escape check and exact native binding identity.

## Recorded results
The untouched compiler ISA module produced 60 forwarding receipts for calls
to its six-word `ins6` constructor. Changing only `i_label` to public in a
control reduced that to 59; both builds still emit the same values for
`i_label` and `i_mov_imm` across signed boundaries. `i_mov_imm`'s
computed `0-1` argument deliberately remains on the existing path.
This is static codegen work, not 60 measured hot calls.

The renamed producer and UTF-8 wrapper both selected by shape. All six valid
negative sources (extra statement, computed field, public wrapper, type cast,
pointer argument, and staged/non-terminal return) emitted byte-identical
on/off images. 500 exact native result checks and 40 ordered trap checks passed.
No timing, full compiler bootstrap or production default changes.
