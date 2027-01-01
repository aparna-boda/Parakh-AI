"""Command line."""

import sys
from collections import Counter
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from parakh_ai import __version__
from parakh_ai.calibrate import Ratings, calibrate
from parakh_ai.gate import Baseline, check_gate, make_baseline, render_gate
from parakh_ai.judge import JudgeError
from parakh_ai.models import RunRecord, Suite
from parakh_ai.plugins import Adapter, PluginError, load_plugin
from parakh_ai.report import problems, render
from parakh_ai.runner import RunError, load_config, load_scorers, rescore, run_suite
from parakh_ai.suite import SuiteError, load_suite

app = typer.Typer(help="Know whether your AI got better or worse before you ship it.")


@app.command()
def version() -> None:
    """Show the version."""
    typer.echo(__version__)


@app.command()
def validate(
    path: Path,
    require_reviewed: bool = typer.Option(False, help="Fail if a person hasn't checked a case."),
) -> None:
    """Check a test suite and summarise what it covers."""
    try:
        suite = load_suite(path)
    except SuiteError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from None

    typer.echo(f"{suite.name} v{suite.version}: {len(suite.cases)} cases")
    for case_type, count in sorted(Counter(case.type.value for case in suite.cases).items()):
        typer.echo(f"  {case_type}: {count}")

    waiting = [case.id for case in suite.cases if not case.reviewed]
    if waiting:
        typer.echo(f"Waiting for human review: {', '.join(waiting)}")
        if require_reviewed:
            raise typer.Exit(1)


def _fail(exc: Exception) -> typer.Exit:
    typer.echo(str(exc), err=True)
    return typer.Exit(1)


def _save(record: RunRecord, out: Path) -> None:
    (out / "run.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")


def _finish(record: RunRecord, suite: Suite, out: Path) -> None:
    """Write the report. Exit with 1 if any case has no usable result."""
    _save(record, out)
    report = render(record, suite)
    (out / "report.md").write_text(report, encoding="utf-8")
    typer.echo(report.splitlines()[0].removeprefix("# "))
    typer.echo(f"Report: {out / 'report.md'}")
    bad = problems(record, suite)
    if bad:
        typer.echo("Incomplete run:\n  " + "\n  ".join(bad), err=True)
        raise typer.Exit(1)


@app.command()
def run(
    config: Path,
    out: Path = typer.Option(Path("runs/latest"), help="Folder for run.json and report.md."),
) -> None:
    """Ask every question, save the answers and score them.

    Checks that fail are shown in the report but don't change the exit code: use
    `parakh gate` to decide. A crash or a missing case does exit with 1.
    """
    sys.path.insert(0, str(config.parent.resolve()))  # plug-ins can sit next to the config
    try:
        settings, suite = load_config(config)
        scorers = load_scorers(settings)
        adapter = load_plugin(settings.adapter.path, Adapter, **settings.adapter.options)
    except (RunError, PluginError, JudgeError) as exc:
        raise _fail(exc) from None
    out.mkdir(parents=True, exist_ok=True)
    record = run_suite(settings, suite, adapter, scorers, save=lambda r: _save(r, out))
    _finish(record, suite, out)


@app.command("rescore")
def rescore_command(
    run_file: Path,
    config: Path,
    out: Path = typer.Option(Path("runs/rescored"), help="Folder for run.json and report.md."),
) -> None:
    """Score saved answers again without calling the AI."""
    sys.path.insert(0, str(config.parent.resolve()))
    try:
        settings, suite = load_config(config)
        saved = RunRecord.model_validate_json(run_file.read_text(encoding="utf-8"))
        record = rescore(saved, suite, load_scorers(settings))
    except (RunError, PluginError, JudgeError, OSError, ValidationError) as exc:
        raise _fail(exc) from None
    out.mkdir(parents=True, exist_ok=True)
    _finish(record, suite, out)


@app.command("calibrate")
def calibrate_command(run_file: Path, ratings_file: Path) -> None:
    """Compare the AI judge with a person's ratings of the same answers.

    Exits with 1 if the judge doesn't agree often enough to be trusted.
    """
    try:
        record = RunRecord.model_validate_json(run_file.read_text(encoding="utf-8"))
        ratings = Ratings.model_validate(yaml.safe_load(ratings_file.read_text(encoding="utf-8")))
        result = calibrate(record, ratings)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        raise _fail(exc) from None
    kappa = "can't be calculated" if result.kappa is None else f"{result.kappa:.2f}"
    typer.echo(f"Compared {result.compared} answers rated by {ratings.rated_by}")
    typer.echo(f"Agreement: {result.agreement:.0%} · Cohen's kappa: {kappa}")
    for line in result.disagreements:
        typer.echo(f"  {line}")
    if not result.independent:
        typer.echo("These ratings aren't independent, so they can't make the judge trusted.")
    typer.echo("Trusted: yes" if result.trusted else "Trusted: no, keep the judge advisory")
    if not result.trusted:
        raise typer.Exit(1)


def _load_run(run_file: Path, suite_file: Path) -> tuple[RunRecord, Suite]:
    record = RunRecord.model_validate_json(run_file.read_text(encoding="utf-8"))
    return record, load_suite(suite_file)


@app.command("gate")
def gate_command(run_file: Path, suite_file: Path, baseline_file: Path) -> None:
    """Compare a run with the last accepted one. Exits with 1 if it must not be released."""
    try:
        record, suite = _load_run(run_file, suite_file)
        baseline = Baseline.model_validate(
            yaml.safe_load(baseline_file.read_text(encoding="utf-8"))
        )
        result = check_gate(record, suite, baseline)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        raise _fail(exc) from None
    typer.echo(render_gate(result, baseline))
    if not result.passed:
        raise typer.Exit(1)


@app.command("accept")
def accept_command(
    run_file: Path,
    suite_file: Path,
    baseline_file: Path,
    because: str = typer.Option(..., help="Why this run is good enough to compare with."),
) -> None:
    """Make a run the new baseline. Do this on purpose, never just to get past the gate."""
    try:
        record, suite = _load_run(run_file, suite_file)
        baseline = make_baseline(record, suite, because)
    except (OSError, ValueError) as exc:
        raise _fail(exc) from None
    text = yaml.safe_dump(baseline.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
    baseline_file.write_text(text, encoding="utf-8")
    typer.echo(f"Accepted the run of {record.started_at}")
