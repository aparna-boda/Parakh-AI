import json
from types import SimpleNamespace

import pytest

from parakh_ai.calibrate import Ratings, calibrate, cohens_kappa
from parakh_ai.judge import (
    ClaimCheck,
    JudgeError,
    Judgement,
    KeyFactsJudge,
    SupportedClaimsJudge,
    strict_schema,
)
from parakh_ai.models import Case, CaseResult, Evidence, Response, RunRecord, Score

CASE = Case(
    id="c",
    type="direct",
    question="Q?",
    expected_sources=["u"],
    key_facts=["logs stay", "XComs go"],
)


def judge(reply, kind=KeyFactsJudge, **options):
    """A judge whose model always sends back `reply`."""
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content=reply if isinstance(reply, str) else json.dumps(reply))
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    made = kind("m", "url", "KEY", refusal_text="I don't know.", client=client, **options)
    return made, calls


def facts(*verdicts):
    return {
        "facts": [{"fact": n, "verdict": v, "quote": "q"} for n, v in enumerate(verdicts, start=1)]
    }


@pytest.mark.parametrize(
    ("verdicts", "passed", "words"),
    [
        (("stated", "stated"), True, "states 2 of 2"),
        (("stated", "missing"), False, 'missing "XComs go"'),
        (("stated", "contradicted"), False, 'contradicts "XComs go"'),
    ],
)
def test_every_fact_must_be_stated(verdicts, passed, words):
    made, _ = judge(facts(*verdicts))
    score = made.score(CASE, Response(answer="a"))
    assert score.passed is passed
    assert words in score.reason
    assert score.advisory  # by default


def test_the_judge_sees_the_facts_and_the_answer():
    made, calls = judge(facts("stated", "stated"))
    made.score(CASE, Response(answer="the logs stay"))
    prompt = calls[0]["messages"][1]["content"]
    assert "1. logs stay\n2. XComs go" in prompt and "the logs stay" in prompt


def test_refusals_are_left_to_the_rule_check():
    made, calls = judge(facts("stated"))
    assert made.score(CASE, Response(answer="I don't know.")) is None
    assert made.score(Case(id="r", type="refuse", question="Q?"), Response(answer="Yes")) is None
    assert calls == []


@pytest.mark.parametrize("reply", ["", "not json", '{"facts": []}', facts("stated")])
def test_an_unusable_reply_is_an_error_never_a_verdict(reply):
    made, _ = judge(reply)
    with pytest.raises(JudgeError):
        made.score(CASE, Response(answer="a"))


ANSWER = Response(answer="Use a transaction.", evidence=[Evidence(source="u", text="offsets")])


def test_a_false_claim_fails_and_is_quoted():
    problem = {"problem": "unsupported", "quote": "Use a transaction", "why": "Not in [1]."}
    made, calls = judge({"problems": [problem]}, SupportedClaimsJudge)
    score = made.score(CASE, ANSWER)
    assert not score.passed and score.advisory
    assert "Use a transaction" in score.reason
    assert "offsets" in calls[0]["messages"][1]["content"]


def test_supported_answers_pass_and_answers_without_sources_fail():
    made, calls = judge({"problems": []}, SupportedClaimsJudge)
    assert made.score(CASE, ANSWER).passed
    assert not made.score(CASE, Response(answer="a")).passed
    assert made.score(CASE, Response(answer="I don't know.")) is None
    assert len(calls) == 1


@pytest.mark.parametrize("model", [Judgement, ClaimCheck])
def test_the_reply_format_fits_strict_mode(model):
    def check(node):
        if isinstance(node, dict):
            assert "$ref" not in node
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    check(strict_schema(model))


def test_a_missing_key_gives_a_clear_error(monkeypatch):
    pytest.importorskip("openai")
    monkeypatch.delenv("KEY", raising=False)
    with pytest.raises(JudgeError, match="KEY"):
        KeyFactsJudge("m", "https://example.com", "KEY")


def test_an_advisory_score_never_decides():
    good, bad = Score(passed=True, reason="r"), Score(passed=False, reason="r", advisory=True)
    assert CaseResult(case_id="c", scores={"rule": good, "judge": bad}).passed
    advisory_pass = Score(passed=True, reason="r", advisory=True)
    assert not CaseResult(case_id="c", scores={"judge": advisory_pass}).passed


# ---------- calibration ----------


def run_with(**verdicts):
    results = [
        CaseResult(case_id=c, scores={"key_facts": Score(passed=p, reason="r", advisory=True)})
        for c, p in verdicts.items()
    ]
    return RunRecord(
        suite="s", suite_version=1, started_at="T", parakh_version="0", config={}, results=results
    )


def ratings(started="T", **values):
    return Ratings(rated_by="A person", run_started_at=started, ratings=values)


def test_kappa_matches_a_worked_example():
    # 20 both yes, 5 yes/no, 10 no/yes, 15 both no: observed 0.7, by chance 0.5
    pairs = [(True, True)] * 20 + [(True, False)] * 5 + [(False, True)] * 10
    pairs += [(False, False)] * 15
    assert cohens_kappa(pairs) == pytest.approx(0.4)
    assert cohens_kappa([(True, True)] * 3) is None


def test_partly_right_counts_as_not_passing():
    result = calibrate(
        run_with(a=True, b=False, c=False), ratings(a="right", b="partly", c="wrong")
    )
    assert (result.agreement, result.kappa, result.trusted) == (1, 1, True)


def test_disagreements_are_listed_and_the_judge_is_not_trusted():
    result = calibrate(run_with(a=True, b=True), ratings(a="right", b="wrong"))
    assert not result.trusted
    assert result.disagreements == ["b: rated wrong, judge pass (r)"]


def test_a_judge_that_passes_everything_is_never_trusted():
    assert not calibrate(run_with(a=True, b=True), ratings(a="right", b="right")).trusted


def test_ratings_made_with_ai_never_make_the_judge_trusted():
    assisted = ratings(a="right", b="wrong").model_copy(update={"independent": False})
    result = calibrate(run_with(a=True, b=False), assisted)
    assert (result.agreement, result.trusted) == (1, False)


def test_ratings_must_cover_the_same_run_and_every_judged_case():
    with pytest.raises(ValueError, match="not T"):
        calibrate(run_with(a=True), ratings(started="other", a="right"))
    with pytest.raises(ValueError, match="no rating for: b"):
        calibrate(run_with(a=True, b=True), ratings(a="right"))
