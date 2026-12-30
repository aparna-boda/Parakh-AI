"""The data passed between suites, adapters and scorers."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CaseType(StrEnum):
    DIRECT = "direct"  # answer is on one page
    MULTI_PAGE = "multi_page"  # needs two or more pages
    FOLLOW_UP = "follow_up"  # only makes sense with the history
    REFUSE = "refuse"  # not in the sources, so the app must say so
    TRICKY = "tricky"  # wrong assumption in the question


class Strict(BaseModel):
    """Unknown fields are errors, so a typo in a suite can't be silently ignored."""

    model_config = ConfigDict(extra="forbid")


class Case(Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    type: CaseType
    question: str = Field(min_length=1)
    history: list[str] = []  # earlier user questions, oldest first
    expected_sources: list[str] = []
    key_facts: list[str] = []
    critical: bool = False  # if this case breaks, the gate always fails
    reviewed: bool = False  # True only after a person has checked the case

    @property
    def must_refuse(self) -> bool:
        return self.type is CaseType.REFUSE

    @model_validator(mode="after")
    def check_expectations(self):
        if self.must_refuse:
            if self.expected_sources or self.key_facts:
                raise ValueError("a refuse case can't have expected_sources or key_facts")
            return self
        if not self.expected_sources or not self.key_facts:
            raise ValueError("needs at least one expected_source and one key_fact")
        if self.type is CaseType.MULTI_PAGE and len(set(self.expected_sources)) < 2:
            raise ValueError("a multi_page case needs two or more different expected_sources")
        if self.type is CaseType.FOLLOW_UP and not self.history:
            raise ValueError("a follow_up case needs history")
        return self


class Suite(Strict):
    name: str
    version: int = Field(ge=1)
    description: str = ""
    cases: list[Case] = Field(min_length=1)

    @model_validator(mode="after")
    def check_unique_ids(self):
        ids = [case.id for case in self.cases]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"duplicate case ids: {', '.join(duplicates)}")
        return self


class Evidence(Strict):
    """One piece of source material the app used, for example a retrieved chunk."""

    source: str
    text: str


class Response(Strict):
    """What an adapter returns for one case."""

    answer: str
    evidence: list[Evidence] = []
    metadata: dict[str, str | int | float | bool | None] = {}  # model, tokens, time


class Score(Strict):
    """What a scorer returns for one case. Always say why."""

    passed: bool
    reason: str = Field(min_length=1)
    advisory: bool = False  # shown in the report, but never decides whether a case passes


class CaseResult(Strict):
    """Everything known about one case in one run."""

    case_id: str
    response: Response | None = None
    error: str | None = None  # the adapter or a scorer crashed
    scores: dict[str, Score] = {}
    seconds: float = 0

    @property
    def passed(self) -> bool:
        """A crash, or a case that nothing checked, is never a pass."""
        deciding = [score for score in self.scores.values() if not score.advisory]
        return not self.error and bool(deciding) and all(score.passed for score in deciding)


class RunRecord(Strict):
    """A saved run. It holds the answers, so it can be scored again without calling the AI."""

    suite: str
    suite_version: int
    started_at: str
    parakh_version: str
    config: dict[str, Any]
    results: list[CaseResult] = []
