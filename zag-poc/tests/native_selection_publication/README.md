# Defensive executable publication: concurrent and mode checks

Replays the actual Linux staging, no-follow checks, and no-replace rename
from the proposed Sylor opt-in source overlay. The exact helpers are
extracted from the pinned source plus that overlay and compiled with the
pinned seed; unused Darwin call edges are stubbed and the witness refuses
to run on Darwin. The full compiler CLI is not rebuilt here.

```sh
bash replay.sh /path/to/Sylor /path/to/pinned/Sylor/zag-poc/znc
```

Under ordinary owner permissions, exactly one of 12 publishers wins in
each of 12 rounds, with no observed partial output or staging remnants.
Twelve independent refusal cases protect existing files, symlinks
(including dangling), directories, bad inputs, and incompatible
staging targets. The small new executable is byte-identical and exits
42. Empty input/output validation is in the focused driver; the
production CLI has its own argument validation.

The original helper could publish mode 0600 or 0300 and report write
success if the inherited umask masked the owner's execute or read
permission. The candidate change checks both bits on the actual new
staging inode before writing or renaming. It respects the caller's
umask, refuses without leaving a file, and does not silently widen
permissions. The unchanged text-output mode remains unaffected.
This tests process-visible atomicity on the current Linux filesystem;
it does not claim crash durability or production CLI rollout.
