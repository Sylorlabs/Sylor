"""Inert effect-graph replay model, not a compiler implementation or timing test.

Source basis: Sylor sema.syl:785-839 at f9e4c532dcd6298b70b24fff69fad2df44684897.
Integer masks, immutable row/call names, exact-key dictionaries, and an abstract
total-like proof callback only. Native AST, map growth and diagnostics are not
simulated. The finite sweep limit belongs to this fixture, not to Sylor.
"""
from dataclasses import dataclass

ALLOC, PANIC, IO, LOCK, FFI, ALL = 1, 2, 4, 8, 128, 1023


@dataclass(frozen=True)
class Row:
    name: str
    intrinsic: int = 0
    calls: tuple[str, ...] = ()
    # None = ordinary row; tuple = total-like row. The proof can read keys
    # outside calls, and succeeds iff these keys currently have no Panic bit.
    proof_reads: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Case:
    label: str
    rows: tuple[Row, ...]
    seeds: tuple[tuple[str, int], ...] = ()
    cap: int = 32


@dataclass
class Cost:
    rows: int = 0
    call_reads: int = 0
    proof_calls: int = 0


# (sweep 0=seed, ordinal within seed/row list, full key, old entry or None, new)
Write = tuple[int, int, str, int | None, int]
Snapshot = tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Observation:
    writes: tuple[Write, ...]
    snapshots: tuple[Snapshot, ...]  # after seeds, then after every sweep
    converged: bool


@dataclass
class Result:
    observation: Observation
    cost: Cost


def seeded(case: Case) -> tuple[dict[str, int], list[Write]]:
    values: dict[str, int] = {}
    writes: list[Write] = []
    for i, (key, mask) in enumerate(case.seeds):
        # The original seed path writes on every extern declaration, even if
        # its key already exists with the same value.
        writes.append((0, i, key, values.get(key), mask))
        values[key] = mask
    return values, writes


def recompute(
    row: Row, ordinal: int, sweep: int, values: dict[str, int],
    writes: list[Write], cost: Cost,
) -> bool:
    # The row transform is shared intentionally: only scheduling is changing.
    cost.rows += 1
    entry = values.get(row.name)
    old = 0 if entry is None else entry
    new = row.intrinsic | old
    for key in row.calls:
        if new == ALL:
            break
        cost.call_reads += 1
        new |= values.get(key, 0)
    if new & PANIC and row.proof_reads is not None:
        cost.proof_calls += 1
        if all(not (values.get(key, 0) & PANIC) for key in row.proof_reads):
            new -= PANIC
    if new == old:
        return False
    writes.append((sweep, ordinal, row.name, entry, new))
    values[row.name] = new
    return True


def finish(writes: list[Write], states: list[Snapshot],
           converged: bool, cost: Cost) -> Result:
    return Result(Observation(tuple(writes), tuple(states), converged), cost)


def original(case: Case) -> Result:
    """Full source-order sweeps, mirroring the pinned analyzer's schedule."""
    values, writes = seeded(case)
    states = [tuple(values.items())]
    cost = Cost()
    for sweep in range(1, case.cap + 1):
        changed = False
        for i, row in enumerate(case.rows):
            if recompute(row, i, sweep, values, writes, cost):
                changed = True
        states.append(tuple(values.items()))
        if not changed:
            return finish(writes, states, True, cost)
    return finish(writes, states, False, cost)


def dirty_replay(case: Case, fault: str = "") -> Result:
    """Pure model of ordered replay; named faults exist only for test controls."""
    if fault not in ("", "omit_own_key", "next_only", "flat_total_only"):
        raise ValueError("unknown fault")
    values, writes = seeded(case)
    states = [tuple(values.items())]
    cost = Cost()

    # Keys are exact strings, not table slots. Deduplicate notifications only;
    # the original flat row.calls tuple is never changed.
    reverse: dict[str, set[int]] = {}
    for i, row in enumerate(case.rows):
        if row.proof_reads is not None and fault != "flat_total_only":
            continue
        keys = row.calls if fault == "omit_own_key" else (row.name,) + row.calls
        for key in keys:
            reverse.setdefault(key, set()).add(i)

    active = set(range(len(case.rows)))  # first sweep must visit every row
    for sweep in range(1, case.cap + 1):
        pending: set[int] = set()
        changed = False
        for i, row in enumerate(case.rows):
            always = row.proof_reads is not None and fault != "flat_total_only"
            if i not in active and not always:
                continue
            if recompute(row, i, sweep, values, writes, cost):
                changed = True
                for subscriber in reverse.get(row.name, ()):
                    # Rows still ahead observe the new key this sweep.
                    # Passed rows and the writer observe it next sweep.
                    if subscriber > i and fault != "next_only":
                        active.add(subscriber)
                    else:
                        pending.add(subscriber)
        states.append(tuple(values.items()))
        if not changed:
            return finish(writes, states, True, cost)
        active = pending  # discard old current marks, never unprocessed future marks
    return finish(writes, states, False, cost)


def require_equal(label: str, found: object, expected: object) -> None:
    if found != expected:
        raise AssertionError(f"{label}: found {found!r}; expected {expected!r}")


def compare(case: Case, expected_writes: tuple[Write, ...],
            expected_last: Snapshot, sweeps: int,
            converged: bool = True) -> tuple[Result, Result]:
    old = original(case)
    new = dirty_replay(case)
    # Independent expected trace catches common errors in the shared transform.
    require_equal(case.label + " old trace", old.observation.writes, expected_writes)
    require_equal(case.label + " old final", old.observation.snapshots[-1], expected_last)
    require_equal(case.label + " old sweeps", len(old.observation.snapshots) - 1, sweeps)
    require_equal(case.label + " old convergence", old.observation.converged, converged)
    require_equal(case.label + " replay trace and all sweep maps",
                  new.observation, old.observation)
    require_equal(case.label + " total-like proof calls",
                  new.cost.proof_calls, old.cost.proof_calls)
    return old, new


def reject_fault(case: Case, fault: str) -> None:
    # A negative control must really disagree on the observable trace/map/
    # termination, not merely perform extra work.
    if dirty_replay(case, fault).observation == original(case).observation:
        raise AssertionError(f"{case.label}: ineffective negative control {fault}")


def main() -> None:
    # Reverse chain: independent exact write order and source-cost formula.
    chain = Case("reverse chain 8", tuple(
        Row(f"n{i}", calls=(f"n{i+1}",)) if i < 7 else Row("n7", ALLOC)
        for i in range(8)
    ))
    old, new = compare(chain, tuple(
        (8-i, i, f"n{i}", None, ALLOC) for i in range(7, -1, -1)
    ), tuple((f"n{i}", ALLOC) for i in range(7, -1, -1)), 9)
    require_equal("reverse chain old row/call counts",
                  (old.cost.rows, old.cost.call_reads), (72, 63))
    require_equal("reverse chain replay row/call counts",
                  (new.cost.rows, new.cost.call_reads), (23, 21))

    # Duplicate declarations and seeds, repeated call names, missing keys,
    # early saturation and absence of a zero-effect row.
    duplicates = Case("duplicates and saturation", (
        Row("watch", calls=("shared", "absent", "shared")),
        Row("shared", ALLOC),
        Row("shared", IO),
        Row("tail", calls=("watch", "shared")),
        Row("sat", ALL, ("shared", "never")),
        Row("zero", calls=("missing",)),
    ), (("foreign", FFI), ("shared", LOCK), ("foreign", IO), ("foreign", IO)))
    old, new = compare(duplicates, (
        (0, 0, "foreign", None, 128), (0, 1, "shared", None, 8),
        (0, 2, "foreign", 128, 4), (0, 3, "foreign", 4, 4),
        (1, 0, "watch", None, 8), (1, 1, "shared", 8, 9),
        (1, 2, "shared", 9, 13), (1, 3, "tail", None, 13),
        (1, 4, "sat", None, 1023), (2, 0, "watch", 8, 13),
    ), (("foreign", 4), ("shared", 13), ("watch", 13),
        ("tail", 13), ("sat", 1023)), 3)
    require_equal("duplicate old row/call counts",
                  (old.cost.rows, old.cost.call_reads), (18, 18))
    require_equal("duplicate replay row/call counts",
                  (new.cost.rows, new.cost.call_reads), (12, 14))

    # Current-sweep marks matter: downstream was clean at sweep 2 entry.
    forward = Case("late write, same-sweep cascade", (
        Row("probe", calls=("late",)),
        Row("downstream", calls=("probe",)),
        Row("late", ALLOC),
    ))
    compare(forward, (
        (1, 2, "late", None, 1),
        (2, 0, "probe", None, 1), (2, 1, "downstream", None, 1),
    ), (("late", 1), ("probe", 1), ("downstream", 1)), 3)
    reject_fault(forward, "next_only")

    # Actual total proof can read more keys than the summary's flat calls.
    # This abstract proof must re-run after the hidden key changes.
    hidden = Case("total-like hidden proof dependency", (
        Row("observer", calls=("guarded",)),
        Row("guarded", PANIC, proof_reads=("proof",)),
        Row("proof", PANIC),
    ))
    old, _ = compare(hidden, (
        (1, 2, "proof", None, 2), (2, 1, "guarded", None, 2),
        (3, 0, "observer", None, 2),
    ), (("proof", 2), ("guarded", 2), ("observer", 2)), 4)
    require_equal("hidden proof calls", old.cost.proof_calls, 4)
    reject_fault(hidden, "flat_total_only")

    # Shared key can change twice per sweep. The ordinary declaration needs
    # its own-key subscription or the total-like clear would hide its write.
    # This only compares a finite prefix; neither scheduler solves oscillation.
    oscillator = Case("nonmonotone shared-key prefix", (
        Row("observer", calls=("shared",)),
        Row("shared", PANIC),
        Row("shared", proof_reads=()),
        Row("tail", calls=("shared",)),
    ), cap=4)
    old, _ = compare(oscillator, tuple(
        write for s in range(1, 5) for write in (
            (s, 1, "shared", None if s == 1 else 0, 2),
            (s, 2, "shared", 2, 0),
        )
    ), (("shared", 0),), 4, converged=False)
    require_equal("oscillator proof calls", old.cost.proof_calls, 4)
    reject_fault(oscillator, "omit_own_key")

    # A seed-driven cycle converges; zero-effect isolated rows stay absent.
    cycle = Case("seeded cycle", (
        Row("a", calls=("b",)),
        Row("b", calls=("a", "external")),
        Row("isolated", calls=("isolated", "missing")),
    ), (("external", FFI),))
    compare(cycle, (
        (0, 0, "external", None, 128), (1, 1, "b", None, 128),
        (2, 0, "a", None, 128),
    ), (("external", 128), ("b", 128), ("a", 128)), 3)
    no_writes = Case("zero-effect self cycle", (
        Row("zero", calls=("zero", "missing")),
        Row("other"),
    ))
    compare(no_writes, (), (), 1)

    print("PASS: seven trace/map controls, three rejected scheduler faults")


if __name__ == "__main__":
    main()
