"""Turn a run into a Markdown report a person can check."""

from parakh_ai.models import RunRecord, Suite

MISSING = "missing from the run"


def problems(record: RunRecord, suite: Suite) -> list[str]:
    """Cases with no usable result. Any of these means the run can't be trusted as a whole."""
    results = {result.case_id: result for result in record.results}
    found = []
    for case in suite.cases:
        result = results.get(case.id)
        if result is None:
            found.append(f"{case.id}: {MISSING}")
        elif result.error:
            found.append(f"{case.id}: {result.error}")
        elif all(score.advisory for score in result.scores.values()):
            found.append(f"{case.id}: no check applied to it")
    return found


def _mark(passed: bool) -> str:
    return "✅" if passed else "❌"


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _quote(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def render(record: RunRecord, suite: Suite) -> str:
    results = {result.case_id: result for result in record.results}
    checks = sorted({name for result in record.results for name in result.scores})
    advisory = {n for r in record.results for n, score in r.scores.items() if score.advisory}
    label = {name: f"{name} (advisory)" if name in advisory else name for name in checks}
    passed = sum(1 for case in suite.cases if case.id in results and results[case.id].passed)
    bad = problems(record, suite)

    lines = [
        f"# {suite.name} v{suite.version}: {passed} of {len(suite.cases)} cases passed",
        "",
        f"Run started {record.started_at} · Parakh-AI {record.parakh_version}",
        "",
        (
            "These are rule checks. They don't judge whether an answer is factually right; "
            "read the answers below against the key facts for that."
        ),
        "",
    ]
    if advisory:
        lines += [
            (
                "Advisory checks are shown but don't decide whether a case passes, because they "
                "haven't been tested against human ratings yet."
            ),
            "",
        ]
    if bad:
        lines += ["**Incomplete run:**", "", *(f"- {_cell(item)}" for item in bad), ""]

    lines += ["| Check | Passed | Applied to |", "|---|---|---|"]
    for name in checks:
        scores = [r.scores[name] for r in record.results if name in r.scores]
        lines.append(f"| {label[name]} | {sum(s.passed for s in scores)} | {len(scores)} |")

    header = ["Case", "Type", *label.values(), "Result"]
    lines += ["", f"| {' | '.join(header)} |", "|---" * len(header) + "|"]
    for case in suite.cases:
        result = results.get(case.id)
        row = [case.id + (" (critical)" if case.critical else ""), case.type.value]
        for name in checks:
            score = result.scores.get(name) if result else None
            row.append(_mark(score.passed) if score else "–")
        row.append(_mark(bool(result and result.passed)))
        lines.append(f"| {' | '.join(row)} |")

    lines += ["", "## Answers", ""]
    for case in suite.cases:
        result = results.get(case.id)
        lines += [f"### {_mark(bool(result and result.passed))} {case.id}", ""]
        lines += [f"*Earlier question:* {_cell(question)}\n" for question in case.history]
        lines += [f"**Question:** {_cell(case.question)}", ""]
        if case.must_refuse:
            lines += ["**Expected:** say that the sources don't answer this", ""]
        else:
            lines += ["**Key facts:**", "", *(f"- {fact}" for fact in case.key_facts), ""]
        if result is None:
            lines += [f"**{MISSING}**", ""]
            continue
        if result.error:
            lines += [f"**Error:** {_cell(result.error)}", ""]
        if result.response:
            lines += ["**Answer:**", "", _quote(result.response.answer), ""]
            if result.response.evidence:
                lines += ["**Sources retrieved:**", ""]
                lines += [f"{i}. {e.source}" for i, e in enumerate(result.response.evidence, 1)]
                lines.append("")
        lines += [
            f"- {_mark(score.passed)} {name}: {_cell(score.reason)}"
            for name, score in result.scores.items()
        ]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
