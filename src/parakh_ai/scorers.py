"""Built-in rule checks. They need no AI, cost nothing and give the same answer every time."""

import re

from parakh_ai.models import Case, CaseType, Response, Score

CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
CODE = re.compile(r"```.*?```|`[^`]*`", re.DOTALL)


def _same_text(text: str) -> str:
    """Ignore case, spacing and curly quotes when comparing."""
    return " ".join(text.lower().replace("\u2019", "'").split())


class SourceFound:
    """Did the app retrieve the page that holds the answer?"""

    name = "source_found"

    def score(self, case: Case, response: Response) -> Score | None:
        if case.must_refuse:
            return None
        ranks: dict[str, int] = {}
        for rank, item in enumerate(response.evidence, start=1):
            ranks.setdefault(item.source, rank)
        found = [f"{url} at {ranks[url]}" for url in case.expected_sources if url in ranks]
        missing = [url for url in case.expected_sources if url not in ranks]
        # A multi-page question needs every page; otherwise any listed page will do.
        passed = not missing if case.type is CaseType.MULTI_PAGE else bool(found)
        reason = f"found: {', '.join(found) or 'none'}"
        if missing:
            reason += f"; not found: {', '.join(missing)}"
        return Score(passed=passed, reason=reason)


class CorrectRefusal:
    """Did the app refuse when it should, and answer when it should?"""

    name = "correct_refusal"

    def __init__(self, refusal_text: str):
        self.refusal_text = _same_text(refusal_text).rstrip(".")

    def score(self, case: Case, response: Response) -> Score:
        refused = self.refusal_text in _same_text(response.answer)
        reason = f"should {'refuse' if case.must_refuse else 'answer'}, and it "
        reason += "refused" if refused else "answered"
        return Score(passed=refused == case.must_refuse, reason=reason)


class ValidCitations:
    """Does the answer cite its sources, and does every [n] point to a real one?"""

    name = "valid_citations"

    def __init__(self, refusal_text: str = ""):
        self.refusal_text = _same_text(refusal_text).rstrip(".")

    def score(self, case: Case, response: Response) -> Score | None:
        refused = self.refusal_text and self.refusal_text in _same_text(response.answer)
        if refused:
            return None
        text = CODE.sub("", response.answer)  # so that arr[0] in code isn't a citation
        cited = sorted({int(n) for group in CITATION.findall(text) for n in group.split(",")})
        if not cited:
            return Score(passed=False, reason="no [n] citation in the answer")
        invalid = [n for n in cited if not 1 <= n <= len(response.evidence)]
        if invalid:
            return Score(passed=False, reason=f"cites sources that don't exist: {invalid}")
        return Score(passed=True, reason=f"cites {cited} of {len(response.evidence)} sources")
