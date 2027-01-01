# Ask-Archie results

Same 16 cases, model and frozen docs each time. One run per version.

| Version | Cases passed | Right page | Answer or refuse | Citations |
|---|---|---|---|---|
| [Baseline](2026-12-29-baseline.md) | 12 of 16 | 13 of 14 | 14 of 16 | 10 of 12 |
| [Citation fix](2026-12-29-citation-fix.md) | 15 of 16 | 13 of 14 | 15 of 16 | 13 of 13 |
| [Citation fix + two-tool search](2026-12-29-two-tool-search.md) | 14 of 16 | 13 of 14 | 14 of 16 | 12 of 12 |

The gate was tested on 1 Jan 2027: it passed an unchanged version and [blocked a bad setting](2027-01-01-gate-test.md).

## What really changed

- **The citation fix worked.** `spark-force-broadcast` and `airflow-rerun-audit-trail` failed on citation format before and pass after, in both runs.
- **The two-tool search didn't fix its case.** `kafka-iceberg-irreversible-changes` now gets pages for both tools, but the wrong Iceberg page, so Archie still refuses.
- **The difference between 15 and 14 is not evidence of a loss.** `iceberg-erasure-request` was refused, answered, then refused again, and neither change targets it. One run per version isn't enough to judge a one-case difference.
- **One pass is a false pass.** `airflow-rerun-audit-trail` never mentions that XComs are lost, so its answer is wrong. It used to fail only because of its citation format. Rule checks can't see this; it is the reason for the AI judge in v0.2.
