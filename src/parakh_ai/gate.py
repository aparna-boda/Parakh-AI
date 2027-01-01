"""Decide whether a run is good enough to release, compared with the last accepted one.

It looks at single cases, not just the total: with a small suite, a total can stay the same
while one answer gets fixed and a more important one breaks.
"""

from enum import StrEnum

from pydantic import Field

from parakh_ai.models import RunRecord, Strict, Suite
from parakh_ai.report import problems

MAX_NEWLY_BROKEN = 2  # more than this fails, even if no single case is critical


class Outcome(StrEnum):
    PASS = "pass"
    FAIL = "fail"


class Baseline(Strict):
    """What the last accepted run passed. Changed only by `parakh accept`, never to get a pass."""

    suite: str
    suite_version: int
    run_started_at: str
    accepted_because: str = Field(min_length=1)
    cases: dict[str, Outcome]


class GateResult(Strict):
    blockers: list[str]
    warnings: list[str]
    fixed: list[str]
    still_failing: list[str]

    @property
    def passed(self) -> bool:
        return not self.blockers


def make_baseline(record: RunRecord, suite: Suite, because: str) -> Baseline:
    bad = problems(record, suite)
    if bad:
        raise ValueError("an incomplete run can't be a baseline:\n  " + "\n  ".join(bad))
    return Baseline(
        suite=record.suite,
        suite_version=record.suite_version,
        run_started_at=record.started_at,
        accepted_because=because,
        cases={r.case_id: Outcome.PASS if r.passed else Outcome.FAIL for r in record.results},
    )


def check_gate(record: RunRecord, suite: Suite, baseline: Baseline) -> GateResult:
    versions = {(item.suite, item.suite_version) for item in (record, baseline)} | {
        (suite.name, suite.version)
    }
    if len(versions) > 1:
        raise ValueError(f"the run, suite and baseline don't match: {sorted(versions)}")

    blockers = [f"no usable result: {item}" for item in problems(record, suite)]
    unusable = {item.split(":", 1)[0] for item in problems(record, suite)}
    results = {result.case_id: result for result in record.results}
    newly_broken, fixed, still_failing, new_cases = [], [], [], []

    for case in suite.cases:
        if case.id in unusable:
            continue
        result, before = results[case.id], baseline.cases.get(case.id)
        if result.passed:
            if before is Outcome.FAIL:
                fixed.append(case.id)
            continue
        why = "; ".join(
            f"{name}: {s.reason}"
            for name, s in result.scores.items()
            if not s.passed and not s.advisory
        )
        line = f"{case.id} ({why})"
        if case.must_refuse:
            blockers.append(f"answered a question it must refuse: {line}")
        elif before is Outcome.FAIL:
            still_failing.append(line)
        elif case.critical:
            blockers.append(f"critical case broke: {line}")
        elif before is None:
            new_cases.append(f"new case fails: {line}")
        else:
            newly_broken.append(line)

    broken = [f"newly broken: {line}" for line in newly_broken]
    if len(newly_broken) > MAX_NEWLY_BROKEN:
        blockers += broken
        broken = []
    return GateResult(
        blockers=blockers, warnings=broken + new_cases, fixed=fixed, still_failing=still_failing
    )


def render_gate(result: GateResult, baseline: Baseline) -> str:
    lines = [
        f"## Gate: {'passed' if result.passed else 'BLOCKED'}",
        "",
        f"Compared with the accepted run of {baseline.run_started_at}.",
        "",
    ]
    for title, items in (
        ("Blocks the release", result.blockers),
        ("Warnings", result.warnings),
        ("Fixed since the accepted run", result.fixed),
        ("Failing before and now", result.still_failing),
    ):
        if items:
            lines += [f"**{title}**", "", *(f"- {' '.join(item.split())}" for item in items), ""]
    return "\n".join(lines).rstrip() + "\n"
