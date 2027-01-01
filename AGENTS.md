# AGENTS.md

Instructions for AI coding agents working on Parakh-AI. Humans: see [README.md](README.md).

## What this project is
A small engine that tests AI apps before release. Requirements: [docs/brief.md](docs/brief.md). Design and scope: [docs/plan.md](docs/plan.md).

## Layout
```
src/parakh_ai/
  models.py     Case, Suite, Response, Score, RunRecord (unknown fields are errors)
  plugins.py    Adapter and Scorer interfaces, load_plugin("package.module:Class")
  suite.py      load and check a YAML suite
  runner.py     run a suite, save answers after each case, rescore saved answers
  scorers.py    built-in rule checks: source_found, correct_refusal, valid_citations
  judge.py      AI judges, advisory only until calibrated; not used by the gate
  calibrate.py  compare a judge with human ratings
  gate.py       compare a run with the accepted baseline and block a bad one
  report.py     Markdown report; lists crashed, missing and unchecked cases
  cli.py        parakh validate, run, rescore, gate, accept, calibrate, version
suites/         one folder per app: suite.yaml, run.yaml, baseline.yaml, adapter, saved results
  ask_archie/corpus/   frozen Apache docs, made by build_corpus.py; never edit by hand
tests/          pytest, offline only
docs/           brief and plan
```

## Commands
```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest -q
parakh validate suites/ask_archie/suite.yaml
```
Run all of these before every commit. They must all pass.

## Rules
1. **Only a person sets `reviewed: true`.** Agents may draft cases but never approve them.
2. **Never change a test case, threshold or baseline just to make a run pass.** Say what failed.
3. **Fail loudly.** A crash, a missing case or an empty result is a failure, never a pass.
4. **App-specific code stays out of the core.** It belongs in an adapter or scorer.
5. **Rules before AI.** Use a judge only when a rule can't do the check.
6. **No keys or personal data** in code, suites, saved runs or logs. Unit tests never call a live model.
7. **Report only measured results** in the README and docs.
8. **Stay in scope.** Check the stop rule in docs/plan.md before adding a feature.
