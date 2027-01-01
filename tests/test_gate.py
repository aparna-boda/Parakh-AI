from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from parakh_ai.cli import app
from parakh_ai.gate import Baseline, check_gate, make_baseline, render_gate
from parakh_ai.models import Case, CaseResult, Response, RunRecord, Score, Suite
from parakh_ai.suite import load_suite


def case(id, type="direct", **changes):
    extra = {} if type == "refuse" else {"expected_sources": ["u"], "key_facts": ["f"]}
    return Case(id=id, type=type, question="Q?", **extra, **changes)


SUITE = Suite(
    name="s",
    version=1,
    cases=[*(case(c) for c in "abcd"), case("key", critical=True), case("no", type="refuse")],
)
ALL = [c.id for c in SUITE.cases]


def run(failing=(), missing=(), crashed=(), advisory_fail=(), version=1):
    results = []
    for case_id in ALL:
        if case_id in missing:
            continue
        scores = {"rule": Score(passed=case_id not in failing, reason="why")}
        if case_id in advisory_fail:
            scores["judge"] = Score(passed=False, reason="judge says no", advisory=True)
        error = "adapter failed" if case_id in crashed else None
        response = None if error else Response(answer="a")
        results.append(
            CaseResult(
                case_id=case_id, response=response, error=error, scores={} if error else scores
            )
        )
    return RunRecord(
        suite="s",
        suite_version=version,
        started_at="T",
        parakh_version="0",
        config={},
        results=results,
    )


def gate(before=(), **now):
    return check_gate(run(**now), SUITE, make_baseline(run(failing=before), SUITE, "test"))


def test_nothing_changed_passes():
    result = gate()
    assert result.passed and not result.warnings


@pytest.mark.parametrize(
    ("failing", "passed"), [(["a"], True), (["a", "b"], True), (["a", "b", "c"], False)]
)
def test_three_newly_broken_cases_block(failing, passed):
    result = gate(failing=failing)
    assert result.passed is passed
    assert len(result.warnings if passed else result.blockers) == len(failing)


def test_one_broken_critical_case_blocks():
    result = gate(failing=["key"])
    assert result.blockers == ["critical case broke: key (rule: why)"]


def test_answering_what_must_be_refused_always_blocks():
    assert not gate(before=["no"], failing=["no"]).passed


@pytest.mark.parametrize("now", [{"crashed": ["a"]}, {"missing": ["a"]}])
def test_a_crash_or_missing_case_blocks_even_if_it_failed_before(now):
    assert not gate(before=["a"], **now).passed


def test_old_failures_and_fixes_are_reported_but_do_not_block():
    result = gate(before=["a", "b", "key"], failing=["a", "key"])
    assert result.passed
    assert result.fixed == ["b"]
    assert len(result.still_failing) == 2


def test_a_fix_does_not_hide_a_critical_break():
    # The total is the same as before: one fixed, one broken.
    assert not gate(before=["a"], failing=["key"]).passed


def test_advisory_checks_never_block():
    assert gate(advisory_fail=["a", "b", "c", "key"]).passed


def test_a_new_failing_case_is_a_warning():
    baseline = make_baseline(run(), SUITE, "test")
    del baseline.cases["a"]
    result = check_gate(run(failing=["a"]), SUITE, baseline)
    assert result.passed and result.warnings == ["new case fails: a (rule: why)"]


def test_different_suite_versions_are_never_compared():
    with pytest.raises(ValueError, match="don't match"):
        gate(version=2)


def test_an_incomplete_run_cannot_become_the_baseline():
    with pytest.raises(ValueError, match="incomplete"):
        make_baseline(run(crashed=["a"]), SUITE, "test")


def test_the_report_says_blocked():
    baseline = make_baseline(run(), SUITE, "test")
    assert "BLOCKED" in render_gate(check_gate(run(failing=["key"]), SUITE, baseline), baseline)


def test_commands(tmp_path):
    suite, good, bad, base = (tmp_path / n for n in ("s.yaml", "good.json", "bad.json", "b.yaml"))
    suite.write_text(yaml.safe_dump(SUITE.model_dump(mode="json")))
    good.write_text(run().model_dump_json())
    bad.write_text(run(failing=["key"]).model_dump_json())
    invoke = CliRunner().invoke
    accepted = invoke(app, ["accept", str(good), str(suite), str(base), "--because", "first"])
    assert accepted.exit_code == 0, accepted.output
    assert Baseline.model_validate(yaml.safe_load(base.read_text())).accepted_because == "first"
    assert invoke(app, ["gate", str(good), str(suite), str(base)]).exit_code == 0
    assert invoke(app, ["gate", str(bad), str(suite), str(base)]).exit_code == 1
    assert invoke(app, ["gate", "missing.json", str(suite), str(base)]).exit_code == 1


def test_the_ask_archie_baseline_covers_every_case():
    folder = Path(__file__).parent.parent / "suites" / "ask_archie"
    baseline = Baseline.model_validate(yaml.safe_load((folder / "baseline.yaml").read_text()))
    suite = load_suite(folder / "suite.yaml")
    assert set(baseline.cases) == {c.id for c in suite.cases}
    assert (baseline.suite, baseline.suite_version) == (suite.name, suite.version)
