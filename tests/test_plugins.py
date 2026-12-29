import pytest

from parakh_ai.models import Case, Response, Score
from parakh_ai.plugins import Adapter, PluginError, Scorer, load_plugin


class EchoAdapter:
    def __init__(self, prefix=""):
        self.prefix = prefix

    def run(self, case):
        return Response(answer=self.prefix + case.question)


class NotEmpty:
    name = "not_empty"

    def score(self, case, response):
        return Score(passed=bool(response.answer), reason="checked the answer length")


CASE = Case(id="a", type="refuse", question="Hi?")


def test_custom_adapter_and_scorer_need_no_core_change():
    adapter = load_plugin(f"{__name__}:EchoAdapter", Adapter, prefix="> ")
    scorer = load_plugin(f"{__name__}:NotEmpty", Scorer)
    response = adapter.run(CASE)
    assert response.answer == "> Hi?"
    assert scorer.score(CASE, response).passed


@pytest.mark.parametrize(
    "path", ["no_colon", ":NoModule", "missing_module:Thing", f"{__name__}:Missing"]
)
def test_bad_paths_give_a_clear_error(path):
    with pytest.raises(PluginError):
        load_plugin(path, Adapter)


def test_wrong_kind_is_rejected():
    with pytest.raises(PluginError, match="not a valid Scorer"):
        load_plugin(f"{__name__}:EchoAdapter", Scorer)
