# Parakh-AI

[![CI](https://github.com/aparna-boda/Parakh-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/aparna-boda/Parakh-AI/actions/workflows/ci.yml)

**Know whether your AI got better or worse before you ship it.** *Parakh* means "to examine quality".

> **Status: working, still early.** You can write a test suite, run it against an AI app, score the answers with rule checks, and block a change that makes them worse. An experimental AI judge is included, but it doesn't decide anything because it isn't reliable enough yet.

## First results

[Ask-Archie](https://github.com/aparna-boda/Ask-Archie), my documentation assistant, on 16 questions a data engineer might check before confirming something to a client:

| Version | Cases passed | Citations |
|---|---|---|
| Baseline | 12 of 16 | 10 of 12 |
| After fixing citations | 15 of 16 | 13 of 13 |
| After also searching each tool separately | 14 of 16 | 12 of 12 |

The numbers need care. The citation fix worked, the second change didn't fix its target case, and the drop from 15 to 14 is one case that changes from run to run. One of the passes is also a wrong answer that rule checks can't catch, which is why an AI judge comes next. [What really changed](suites/ask_archie/results/README.md).

**The gate works.** I raised one search setting in Ask-Archie, a change that looks harmless. The score fell to 8 of 16 and the gate [blocked it](suites/ask_archie/results/2027-01-01-gate-test.md). The unchanged version passed.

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

To test your own app, write an adapter (one class with a `run` method), point a [run file](suites/ask_archie/run.yaml) at it and use `parakh run run.yaml`. `parakh rescore` scores saved answers again without calling the AI. `parakh gate` compares a run with the last accepted one and exits with 1 if it must not be released. The Ask-Archie test runs from the **Test Ask-Archie** workflow and needs a `GROQ_API_KEY` secret.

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
| v0.1 | Runner, rule-based scorers, report; first baseline for [Ask-Archie](https://github.com/aparna-boda/Ask-Archie) | Working, 16 of 40 cases |
| v0.2 | Case-by-case gate (done); AI judge, calibrated against human ratings (experimental: the free model tried so far missed false claims) | In progress |
| Later | PII, SQL conversion and agent checks, each added when a real project needs it | Planned |

More detail: [one-page brief](docs/brief.md) · [plan](docs/plan.md)

## Why not promptfoo, DeepEval or Ragas?

They are good tools with far more features, and Parakh-AI borrows ideas from them. This is my own approach to a known problem, tested on my own projects. A fair comparison, based on trying them on the same questions, will be added here.

---

Built by [Aparna Kotakonda](https://github.com/aparna-boda) · [LinkedIn](https://www.linkedin.com/in/aparna-kotakonda/) · MIT licence
