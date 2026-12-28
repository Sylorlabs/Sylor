"""Small offline policy consumer. It never runs a benchmark or emits a plan."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Artifact:
    source: str
    elf: str
    role: str
    build_evidence: str

    def label(self):
        return f"{self.role}:{self.elf[:12]}"


@dataclass(frozen=True)
class Scenario:
    name: str
    fixture: str
    environment: str
    metric: str

    def key(self):
        return self.name, self.metric


@dataclass(frozen=True)
class Pair:
    candidate: Artifact
    reference: Artifact
    scenario: Scenario
    domain: str
    cohort: str
    n: int
    lower: Decimal
    upper: Decimal
    same_output: bool


@dataclass(frozen=True)
class Cost:
    candidate: Artifact
    reference: Artifact
    domain: str
    measure: str
    scope: tuple[Scenario, ...]
    receipt: str
    before: int
    after: int


class Policy:
    """Default Performance then Efficiency; rerun is another attempt, not reset."""
    def __init__(self, stock, protected, domain):
        if domain not in ("archive", "synthetic") or not protected or len({s.key() for s in protected})!=len(protected):
            raise ValueError("invalid policy cohort/scenario set")
        self.incumbent = stock
        self.protected = tuple(protected)
        self.domain = domain
        self.performance_anchors = ()
        self.history = []
        self.ids = set()

    def run(self, attempt, layer, candidate, rows, cost=None):
        if not attempt or attempt in self.ids:
            raise ValueError("attempt ID must be fresh")
        if layer not in ("performance", "efficiency"):
            raise ValueError("unknown layer")
        self.ids.add(attempt)
        previous = self.incumbent
        anchors = self.performance_anchors
        refs = tuple(dict.fromkeys((previous, *anchors)))
        issues = []
        confirmed = []
        better_now = False
        for ref in refs:
            for expected in self.protected:
                named = [r for r in rows if r.scenario.name == expected.name]
                # Multiple direct comparisons in different scopes do not mix.
                possible = [r for r in named if r.candidate==candidate and r.reference==ref and
                            r.scenario==expected and r.domain==self.domain]
                key = {"scenario":expected.name,"metric":expected.metric,"reference":ref.label()}
                if len(possible)!=1:
                    why = "duplicate_pair" if possible else ("not_comparable" if named else "missing_pair")
                else:
                    row = possible[0]
                    if row.same_output is not True:
                        why = "different_output"
                    elif (type(row.n) is not int or row.n < 12 or
                          type(row.lower) is not Decimal or type(row.upper) is not Decimal or
                          not row.lower.is_finite() or not row.upper.is_finite() or
                          not (0 < row.lower <= row.upper) or
                          type(row.cohort) is not str or not row.cohort.strip()):
                        why = "insufficient_pair"
                    elif row.upper >= 1:
                        why = "regression" if row.lower > 1 else "nonregression_not_established"
                    else:
                        confirmed.append({**key, "paired_upper":str(row.upper),"cohort":row.cohort})
                        better_now = better_now or (ref==previous and row.upper < 1)
                        continue
                issues.append({**key,"reason":why})
        if candidate==previous:
            issues.append({"reason":"already_incumbent"})
        if layer=="performance":
            if not better_now:
                issues.append({"reason":"no_confirmed_improvement_against_incumbent"})
        else:
            if not anchors:
                issues.append({"reason":"no_performance_lock"})
            if not (cost and cost.candidate==candidate and cost.reference==previous and cost.domain==self.domain
                    and cost.measure=="peak_scratch_bytes_all_protected" and cost.scope==self.protected and bool(cost.receipt)
                    and type(cost.before) is int and type(cost.after) is int
                    and 0<=cost.after<cost.before):
                issues.append({"reason":"no_comparable_efficiency_improvement"})
        if not issues:
            self.incumbent = candidate
            if layer=="performance":
                self.performance_anchors += (candidate,)
        verdict = {"attempt":attempt,"layer":layer,"candidate":candidate.label(),"before":previous.label(),
                   "after":self.incumbent.label(),"accepted":not issues,"confirmed_rows":confirmed,"issues":issues,
                   "locked_performance":[a.label() for a in self.performance_anchors]}
        self.history.append(verdict)
        return verdict
