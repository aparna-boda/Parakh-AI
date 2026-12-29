import pytest
from typer.testing import CliRunner

from parakh_ai.cli import app
from parakh_ai.models import Case, Evidence, Response, RunRecord, Score, Suite
from parakh_ai.report import problems, render
from parakh_ai.runner import RunConfig, RunError, rescore, run_suite
from parakh_ai.scorers import CorrectRefusal, SourceFound, ValidCitations

REFUSAL = "I don't know that."
A, B = "https://example.com/a", "https://example.com/b"


def case(type="direct", **changes):
    data = {"id": "c", "type": type, "question": "Q?"}
    if type != "refuse":
        data |= {"expected_sources": [A], "key_facts": ["fact"]}
    return Case.model_validate(data | changes)


def response(answer="Yes [1].", sources=(A,)):
    return Response(answer=answer, evidence=[Evidence(source=s, text="t") for s in sources])


# ---------- rule checks ----------


@pytest.mark.parametrize(
    ("test_case", "sources", "expected"),
    [
        (case(), (B, A), True),
        (case(), (B,), False),
        (case(), (), False),
        (case(expected_sources=[A, B]), (B,), True),
        (case("multi_page", expected_sources=[A, B]), (B,), False),
        (case("multi_page", expected_sources=[A, B]), (B, A), True),
    ],
)
def test_source_found(test_case, sources, expected):
    assert SourceFound().score(test_case, response(sources=sources)).passed is expected


def test_source_found_does_not_apply_to_refusals():
    assert SourceFound().score(case("refuse"), response()) is None


@pytest.mark.parametrize(
    ("type", "answer", "expected"),
    [
        ("refuse", "I don\u2019t know that", True),  # curly quote, no full stop
        ("refuse", "Yes, definitely 30%.", False),
        ("direct", "Yes [1].", True),
        ("direct", REFUSAL, False),
    ],
)
def test_correct_refusal(type, answer, expected):
    assert CorrectRefusal(REFUSAL).score(case(type), response(answer)).passed is expected


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("Yes [1].", True),
        ("Yes [1, 2].", True),
        ("Yes.", False),
        ("Yes [3].", False),
        ("Yes [0].", False),
        ("Use `rows[1]` here.", False),  # code is not a citation
        ("Use `rows[9]` here [1].", True),
    ],
)
def test_valid_citations(answer, expected):
    score = ValidCitations(REFUSAL).score(case(), response(answer, sources=(A, B)))
    assert score.passed is expected


def test_a_refusal_needs_no_citation():
    assert ValidCitations(REFUSAL).score(case("refuse"), response(REFUSAL)) is None


# ---------- runner ----------

SUITE = Suite(name="s", version=1, cases=[case(id="good"), case(id="crash"), case(id="last")])
CONFIG = RunConfig.model_validate(
    {"suite": "s.yaml", "adapter": {"path": "x:Y"}, "scorers": [{"path": "x:Z"}]}
)


class Flaky:
    def run(self, case):
        if case.id == "crash":
            raise TimeoutError("too slow")
        return response()


class Broken:
    name = "broken"

    def score(self, case, response):
        raise KeyError("oops")


class NotForMe:
    name = "not_for_me"

    def score(self, case, response):
        return None


def test_a_crash_is_a_failure_and_the_run_continues():
    saved = []
    record = run_suite(
        CONFIG, SUITE, Flaky(), [SourceFound()], lambda r: saved.append(len(r.results))
    )
    assert [r.passed for r in record.results] == [True, False, True]
    assert problems(record, SUITE) == ["crash: adapter failed: TimeoutError: too slow"]
    assert saved == [1, 2, 3]  # kept after every case


def test_a_broken_scorer_is_never_a_pass():
    record = run_suite(CONFIG, SUITE, Flaky(), [SourceFound(), Broken()])
    assert not any(r.passed for r in record.results)


def test_a_case_nothing_checked_is_never_a_pass():
    record = run_suite(CONFIG, SUITE, Flaky(), [NotForMe()])
    assert not any(r.passed for r in record.results)
    assert len(problems(record, SUITE)) == 3


def test_a_missing_case_is_reported():
    record = run_suite(CONFIG, SUITE, Flaky(), [SourceFound()])
    record.results.pop()
    assert "last: missing from the run" in problems(record, SUITE)
    assert "1 of 3 cases passed" in render(record, SUITE)


def test_rescore_uses_saved_answers():
    class AlwaysFails:
        name = "strict"

        def score(self, case, response):
            return Score(passed=False, reason="no")

    record = run_suite(CONFIG, SUITE, Flaky(), [SourceFound()])
    copy = RunRecord.model_validate_json(record.model_dump_json())
    again = rescore(copy, SUITE, [AlwaysFails()])
    assert [list(r.scores) for r in again.results] == [["strict"], [], ["strict"]]
    assert again.results[1].error  # a crash stays a crash

    changed = SUITE.model_copy(update={"version": 2})
    with pytest.raises(RunError, match="v1.*v2"):
        rescore(copy, changed, [SourceFound()])


# ---------- command line ----------

PLUGIN = """
from parakh_ai.models import Evidence, Response

class Echo:
    def __init__(self, crash=False):
        self.crash = crash
    def run(self, case):
        if self.crash:
            raise RuntimeError("down")
        return Response(answer="Yes [1].", evidence=[Evidence(source="https://e.com", text="t")])
"""


@pytest.mark.parametrize(("crash", "exit_code"), [("false", 0), ("true", 1)])
def test_run_and_rescore_commands(tmp_path, crash, exit_code):
    module = f"echo_plugin_{crash}"
    (tmp_path / f"{module}.py").write_text(PLUGIN)
    (tmp_path / "suite.yaml").write_text(
        "name: s\nversion: 1\ncases:\n"
        "  - {id: a, type: direct, question: Q, expected_sources: ['https://e.com'], key_facts: [f]}\n"
    )
    config = tmp_path / "run.yaml"
    config.write_text(
        f"suite: suite.yaml\nadapter: {{path: '{module}:Echo', options: {{crash: {crash}}}}}\n"
        "scorers: [{path: 'parakh_ai.scorers:SourceFound'}]\n"
    )
    out = tmp_path / "out"
    result = CliRunner().invoke(app, ["run", str(config), "--out", str(out)])
    assert result.exit_code == exit_code, result.output
    assert (out / "report.md").exists()

    again = ["rescore", str(out / "run.json"), str(config), "--out", str(tmp_path / "again")]
    assert CliRunner().invoke(app, again).exit_code == exit_code
