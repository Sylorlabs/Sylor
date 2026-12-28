# Next falsifier: tag first, then snapshot selected payload

The borrowed resolver still evaluates `switch(d.*)` for each declaration
visited. Native code copied the entire 232-byte Node into a frame slot
before looking at its tag. This is current codegen behavior, not inherently
required for testing the tag. A raw pointer to the original payload is
not equivalent to a captured value.

`capture-snapshot.syl` exits 42 under the pinned reference focused driver
and ordinary pinned `znc --strict`. It updates the original union inside the
chosen arm, reads the previously captured i64/string, changes the captured
struct, and checks the original wasn't changed by the capture write.
`guard.syl` is a separate focused-driver exit-42 control for one-time
subject effects, statement/expression dispatch, scalar/aggregate/uncaptured
arms, default, priority, grouped tags and original mutation.

Experiment: evaluate subject once, preserve tag and address, dispatch without
the full copy. For a supported single-tag arm, copy the exact known live
payload width before any user arm instructions, keeping the existing capture
semantics and frame budget. For no capture, copy nothing. Reject unknown
representations, unproved access conditions and grouped payload captures
initially. Treat scalar width, shallow resource identity, branch priority,
observable memory access, and post-capture alias and lifetime as evidence
obligations. Keep the default path unchanged until native differential tests
and timing floors pass, including capture-heavy and wide-active holdouts.
Do not assume reference or unsafe memory observation can be optimized away.
