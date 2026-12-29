# Plan

*Draft, 29 Dec 2026. Thresholds are proposals until the first real run.*

## First app tested: Ask-Archie
A question-answering app over data and AI documentation. Target: 40 cases.

**Who is asking:** a senior data engineer double-checking a statement before confirming it to a client. Cases describe real situations and decisions, not "what is the default for X?". Many ask "can I confirm...?" when the right answer is no or not quite, because a confident wrong yes is the most costly failure.

| Type | Cases | What it tests |
|---|---|---|
| `direct` | 14 | Finding and using one page |
| `multi_page` | 6 | Combining pages |
| `follow_up` | 6 | Using the earlier question |
| `refuse` | 8 | Saying "I don't know" when the docs don't cover it |
| `tricky` | 6 | Correcting a wrong assumption |

- Ten cases are a holdout, not looked at while tuning.
- Sources will be a frozen copy of a few Spark, Kafka, Airflow and Iceberg pages, because live docs change. Licences are checked first.
- A person reviews every case before it counts.
- Every case is also asked without the sources. If the model still gets it right, the case says little about retrieval, so it is reported separately or replaced.

## Scorers
| Scorer | Kind | Version |
|---|---|---|
| Source found, source rank | Rule | v0.1 |
| Correct refusal | Rule | v0.1 |
| Valid citations | Rule | v0.1 |
| Faithfulness: is every claim supported by the evidence? | AI judge | v0.2 |
| Correctness: are the key facts there? | AI judge | v0.2 |

The judge is a different model from the one being tested. It can fail a build only when it agrees with human ratings at least 85% of the time with kappa of 0.6 or more.

## Gate
With 40 cases, one case is 2.5 points, and a 90% score has a 95% range of about 77% to 96%. So the gate looks at individual cases, not just the total.

| What happened | Result |
|---|---|
| A `critical` case breaks | Fail |
| A `refuse` case gets an answer | Fail |
| Three or more cases newly break | Fail |
| One or two newly break | Warn |
| The run crashes or a case is missing | Fail |

## Stop rule
v0.2 is finished when it scores Ask-Archie and fails CI on a real drop in quality. New features wait until a project needs them.
