from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from parakh_ai.cli import app
from parakh_ai.models import Case, Suite
from parakh_ai.suite import SuiteError, load_suite

ASK_ARCHIE = Path(__file__).parent.parent / "suites" / "ask_archie" / "suite.yaml"


def make_case(**changes):
    case = {
        "id": "a-case",
        "type": "direct",
        "question": "What is X?",
        "expected_sources": ["https://example.com/x"],
        "key_facts": ["X is Y"],
    }
    return case | changes


def test_ask_archie_suite_loads():
    suite = load_suite(ASK_ARCHIE)
    assert suite.name == "ask-archie"
    assert any(case.must_refuse for case in suite.cases)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"key_facts": []}, "key_fact"),
        ({"expected_sources": []}, "expected_source"),
        ({"type": "refuse"}, "refuse case"),
        ({"type": "multi_page"}, "two or more"),
        ({"type": "follow_up"}, "history"),
        ({"key_fact": ["typo in the field name"]}, "Extra inputs"),
        ({"id": "Bad ID"}, "pattern"),
    ],
)
def test_bad_cases_are_rejected(changes, message):
    with pytest.raises(ValidationError, match=message):
        Case.model_validate(make_case(**changes))


def test_duplicate_ids_are_rejected():
    with pytest.raises(ValidationError, match="duplicate case ids: a-case"):
        Suite.model_validate({"name": "s", "version": 1, "cases": [make_case(), make_case()]})


@pytest.mark.parametrize("text", ["", "cases: [", "name: s\nversion: 1\ncases: []\n"])
def test_unusable_files_give_a_clear_error(tmp_path, text):
    path = tmp_path / "suite.yaml"
    path.write_text(text)
    with pytest.raises(SuiteError, match="suite.yaml"):
        load_suite(path)


def test_validate_command(tmp_path):
    runner = CliRunner()
    path = tmp_path / "suite.yaml"
    path.write_text(
        'name: s\nversion: 1\ncases:\n  - {id: no-price, type: refuse, question: "How much?"}\n'
    )
    assert runner.invoke(app, ["validate", str(path)]).exit_code == 0
    # An unreviewed case must be able to block a release.
    assert runner.invoke(app, ["validate", str(path), "--require-reviewed"]).exit_code == 1
    assert runner.invoke(app, ["validate", str(tmp_path / "missing.yaml")]).exit_code == 1
