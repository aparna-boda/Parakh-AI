---
paths:
  - "suites/**/*.yaml"
---

# Test suite rules

- Check every key fact against its source page before adding a case. Write facts in your own words.
- New cases start without `reviewed`, so they count as unreviewed.
- Never rename a case id once a run has used it: comparisons depend on it.
- Raise the suite `version` when the meaning of an existing case changes.
- Mark a case `critical` only if one failure should block a release.
- Ask-Archie cases sound like a senior data engineer checking something before confirming it to a client. Describe a situation; avoid plain definition or default-value questions.
- Keep situations invented. Never use a real client, employer, dataset or configuration.
