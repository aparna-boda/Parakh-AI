"""Command line."""

from collections import Counter
from pathlib import Path

import typer

from parakh_ai import __version__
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
