"""Run a suite against an AI app, save the answers and score them."""

import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field, ValidationError

from parakh_ai import __version__
from parakh_ai.models import Case, CaseResult, RunRecord, Strict, Suite
from parakh_ai.plugins import Adapter, PluginError, Scorer, load_plugin
from parakh_ai.suite import SuiteError, load_suite


class RunError(ValueError):
    """The run can't start or finish, with a message that says why."""


class PluginSpec(Strict):
    path: str
    options: dict[str, Any] = Field(default_factory=dict)


class RunConfig(Strict):
    """What to run. `suite` is relative to the config file."""

    suite: str
    adapter: PluginSpec
    scorers: list[PluginSpec] = Field(min_length=1)


def load_config(path: Path) -> tuple[RunConfig, Suite]:
    try:
        config = RunConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        return config, load_suite(path.parent / config.suite)
    except (OSError, yaml.YAMLError, ValidationError, SuiteError) as exc:
        raise RunError(f"can't use {path}: {exc}") from exc


def load_scorers(config: RunConfig) -> list[Scorer]:
    scorers = [load_plugin(spec.path, Scorer, **spec.options) for spec in config.scorers]
    names = [scorer.name for scorer in scorers]
    if len(set(names)) != len(names):
        raise PluginError(f"scorer names must be different: {', '.join(names)}")
    return scorers


def score_case(case: Case, result: CaseResult, scorers: list[Scorer]) -> None:
    result.scores = {}
    if result.response is None:
        return
    for scorer in scorers:
        try:
            score = scorer.score(case, result.response)
        except Exception as exc:  # noqa: BLE001 - one broken check must not hide the rest of the run
            result.error = f"scorer {scorer.name} crashed: {type(exc).__name__}: {exc}"
            continue
        if score is not None:
            result.scores[scorer.name] = score


def run_suite(
    config: RunConfig,
    suite: Suite,
    adapter: Adapter,
    scorers: list[Scorer],
    save: Callable[[RunRecord], None] = lambda record: None,
) -> RunRecord:
    """Ask every question. `save` is called after each one, so a crash keeps what's done."""
    record = RunRecord(
        suite=suite.name,
        suite_version=suite.version,
        started_at=datetime.now(UTC).isoformat(timespec="seconds"),
        parakh_version=__version__,
        config=config.model_dump(),
    )
    for case in suite.cases:
        result = CaseResult(case_id=case.id)
        start = time.perf_counter()
        try:
            result.response = adapter.run(case)
        except Exception as exc:  # noqa: BLE001 - recorded as a failure, never skipped
            result.error = f"adapter failed: {type(exc).__name__}: {exc}"
        result.seconds = round(time.perf_counter() - start, 1)
        score_case(case, result, scorers)
        record.results.append(result)
        save(record)
    return record


def rescore(record: RunRecord, suite: Suite, scorers: list[Scorer]) -> RunRecord:
    """Score saved answers again without calling the AI."""
    if (record.suite, record.suite_version) != (suite.name, suite.version):
        raise RunError(
            f"the run used {record.suite} v{record.suite_version}, "
            f"but the suite is now {suite.name} v{suite.version}"
        )
    record = record.model_copy(deep=True)
    by_id = {result.case_id: result for result in record.results}
    for case in suite.cases:
        result = by_id.get(case.id)
        if result is None:
            continue  # the report counts it as missing
        if result.response is not None:
            result.error = None
        score_case(case, result, scorers)
    return record
