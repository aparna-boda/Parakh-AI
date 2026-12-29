"""Load a test suite from YAML."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from parakh_ai.models import Suite


class SuiteError(ValueError):
    """The suite can't be used, with a message that says what to fix."""


def load_suite(path: str | Path) -> Suite:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return Suite.model_validate(data)
    except (OSError, yaml.YAMLError) as exc:
        raise SuiteError(f"can't read {path}: {exc}") from exc
    except ValidationError as exc:
        problems = []
        for error in exc.errors():
            where = ".".join(str(part) for part in error["loc"]) or "suite"
            problems.append(f"  {where}: {error['msg']}")
        raise SuiteError(f"{path} is not valid:\n" + "\n".join(problems)) from exc
