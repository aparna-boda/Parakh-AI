# Parakh-AI: one-page brief

*Draft, 29 Dec 2026*

## Who it is for
A developer or small team changing an AI app (chatbot, agent, extraction or conversion job) who needs to know whether the change is safe to release.

## Questions it must answer
1. Did this change break anything that worked before?
2. Which cases broke, and why?
3. Can the AI judge's verdicts be trusted?

## What v0.2 must do
| # | Requirement | Accepted when |
|---|---|---|
| R1 | Test an AI app without changing the core | Ask-Archie runs through one adapter class |
| R2 | Check answers with rules first | Source found, correct refusal and valid citations need no AI call |
| R3 | Compare runs case by case | The report lists newly broken and newly fixed cases |
| R4 | Block bad changes | A deliberately broken change fails CI |
| R5 | Prove the judge is reliable | Agreement with human ratings and Cohen's kappa are published |
| R6 | Never hide a failure | A crashed run or missing case counts as a failure |
| R7 | Only count checked tests | Unreviewed cases can block a release |

## Out of scope for v0.2
Dashboard, live monitoring, generated test sets, hosted service.
