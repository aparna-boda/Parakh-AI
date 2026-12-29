# Parakh-AI

[![CI](https://github.com/aparna-boda/Parakh-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/aparna-boda/Parakh-AI/actions/workflows/ci.yml)

**Know whether your AI got better or worse before you ship it.** *Parakh* means "to examine quality".

> **Status: early work in progress.** Today you can write and validate test suites and define plug-ins. Running, scoring and the CI gate come next. There are no results to show yet.

## The problem

You change a prompt, a model or a retrieval setting. The answers look fine when you try a few. Did anything break? Parakh-AI will answer that with evidence: run a fixed set of questions, score the answers, compare them case by case with the last accepted run, and fail CI when quality drops.

## How it will work

```
 test suite ──► adapter ──► saved run ──► scorers ──► compare ──► report + CI pass / fail
 (YAML)         calls your   answers and   rules first,  against the
                AI app       evidence      AI judge      accepted run
                                           second
```

Three ideas guide the design:

- **Customise without touching the core.** An adapter connects your AI app; a scorer checks what matters to you. Each is one small class.
- **Rules before judges.** Checks that need no AI are free and repeatable, so they come first.
- **Don't trust the judge until it's tested.** The AI judge is compared with human ratings, and it can't fail a build until it agrees with them often enough.

## Try it

```bash
git clone https://github.com/aparna-boda/Parakh-AI.git && cd Parakh-AI
pip install -e ".[dev]"          # Python 3.11+
parakh validate suites/ask_archie/suite.yaml
```

A test case looks like this:

```yaml
- id: spark-force-broadcast
  type: direct
  question: >-
    I'm about to tell the client that adding a broadcast hint guarantees Spark will
    broadcast their 60 MB lookup table. Is that safe to promise?
  expected_sources:
    - https://spark.apache.org/docs/latest/sql-performance-tuning.html
  key_facts:
    - It is not a guarantee, because a join strategy may not support every join type
```

## Roadmap

| Version | What it adds | Status |
|---|---|---|
| Setup | Suite format, validation, plug-in design | Done |
| v0.1 | Runner, rule-based scorers, report; first baseline for [Ask-Archie](https://github.com/aparna-boda/Ask-Archie) | Next |
| v0.2 | AI judge, calibration against human ratings, case-by-case CI gate | Planned |
| Later | PII, SQL conversion and agent checks, each added when a real project needs it | Planned |

More detail: [one-page brief](docs/brief.md) · [plan](docs/plan.md)

## Why not promptfoo, DeepEval or Ragas?

They are good tools with far more features, and Parakh-AI borrows ideas from them. This is my own approach to a known problem, proven on my own projects. A fair comparison, based on trying them on the same questions, will be added here before v0.1.

---

Built by [Aparna Kotakonda](https://github.com/aparna-boda) · [LinkedIn](https://www.linkedin.com/in/aparna-kotakonda/) · MIT licence
