"""Bounded self-application admission contract; synthetic receipt tests, not a timing engine."""
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Tuple

METRICS = ("bootstrap", "codegen", "encoder", "parser")
Metric = Tuple[str, Fraction]

@dataclass(frozen=True)
class State:
    source: str
    target: str
    policy: str
    oracle: str
    image: str
    performance_reference: str
    metrics: Tuple[str, ...]
    hard_rss: int
    rss: int
    energy: int
    phase: int = 0

@dataclass(frozen=True)
class Receipt:
    parent: str
    image: str
    source: str
    target: str
    policy: str
    oracle: str
    correctness: bool
    stage2: str
    stage3: str
    controls_stable: bool
    measurement_reference: str
    upper_ratios: Tuple[Metric, ...]
    rss: int
    energy: int

def admit(state: State, receipt: Receipt, layer: str):
    """Only default Performance -> Efficiency, no rebase or custom-layer claim.

    upper_ratios must come from a separately verified, paired measurement
    campaign against performance_reference. This evaluator does not validate
    raw measurements or signatures, prove semantics, or execute a compiler.
    """
    if ((state.phase, layer) not in ((0, "performance"), (1, "efficiency"))
        or receipt.parent != state.image or receipt.source != state.source
        or receipt.target != state.target or receipt.policy != state.policy
        or receipt.oracle != state.oracle or not receipt.correctness
        or receipt.stage2 != receipt.stage3 or receipt.stage3 != receipt.image
        or not receipt.controls_stable
        or receipt.measurement_reference != state.performance_reference
        or not (0 < receipt.rss <= state.hard_rss) or receipt.energy <= 0):
        return None
    ratios = dict(receipt.upper_ratios)
    if len(ratios) != len(receipt.upper_ratios) or set(ratios) != set(state.metrics):
        return None
    if any(not isinstance(r, Fraction) or not 0 < r <= 1 for r in ratios.values()):
        return None
    if layer == "performance":
        if not any(r <= Fraction(99, 100) for r in ratios.values()):
            return None
        return replace(state, image=receipt.image, performance_reference=receipt.image,
                       rss=receipt.rss, energy=receipt.energy, phase=1)
    if not (receipt.rss <= state.rss and receipt.energy <= state.energy
            and (receipt.rss < state.rss or receipt.energy < state.energy)):
        return None
    return replace(state, image=receipt.image, rss=receipt.rss, energy=receipt.energy, phase=2)

def ratio(**kwargs):
    return tuple((name, Fraction(kwargs.get(name, 1))) for name in METRICS)

def main():
    state = State("S", "linux-x86_64", "P-E", "oracle-v1", "G0", "G0", METRICS, 1300, 1000, 100)
    p = Receipt("G0", "G1", "S", "linux-x86_64", "P-E", "oracle-v1", True,
                "G1", "G1", True, "G0", ratio(parser="0.80", encoder="0.96", bootstrap="0.95"), 1100, 95)
    pstate = admit(state, p, "performance")
    assert pstate is not None and pstate.performance_reference == "G1"
    e = Receipt("G1", "G2", "S", "linux-x86_64", "P-E", "oracle-v1", True,
                "G2", "G2", True, "G1", ratio(encoder="0.99"), 900, 90)
    estate = admit(pstate, e, "efficiency")
    assert estate is not None and estate.performance_reference == "G1" and estate.image == "G2"
    cases = [
        ("bad correctness", state, replace(p, correctness=False), "performance"),
        ("one-workload loss", state, replace(p, upper_ratios=ratio(parser="0.5", encoder="1.001")), "performance"),
        ("different source", state, replace(p, source="S2"), "performance"),
        ("different target", state, replace(p, target="macos-arm64"), "performance"),
        ("wrong parent", state, replace(p, parent="G9"), "performance"),
        ("non-fixed-point", state, replace(p, stage3="G9"), "performance"),
        ("wrong candidate image", state, replace(p, stage2="G9", stage3="G9"), "performance"),
        ("unstable controls", state, replace(p, controls_stable=False), "performance"),
        ("missing metric", state, replace(p, upper_ratios=(("parser", Fraction(1, 2)),)), "performance"),
        ("duplicate metric", state, replace(p, upper_ratios=p.upper_ratios + (("parser", Fraction(1, 2)),)), "performance"),
        ("hard RSS budget", state, replace(p, rss=1301), "performance"),
        ("no proven 1% win", state, replace(p, upper_ratios=ratio(parser="0.995")), "performance"),
        ("efficiency slows one lock", pstate, replace(e, upper_ratios=ratio(parser="1.0001")), "efficiency"),
        ("efficiency rebases to different image", pstate, replace(e, measurement_reference="G0"), "efficiency"),
        ("efficiency changes policy", pstate, replace(e, policy="E-P"), "efficiency"),
        ("efficiency resource regression", pstate, replace(e, energy=110), "efficiency"),
        ("unconfigured reverse order", state, p, "efficiency"),
        ("silent rerun after policy completion", estate, replace(e, parent="G2"), "performance"),
    ]
    for name, s, r, layer in cases:
        assert admit(s, r, layer) is None, name
    print(f"{len(cases)+2}/{len(cases)+2} synthetic admission controls; no compiler run or timing")
if __name__ == "__main__":
    main()
