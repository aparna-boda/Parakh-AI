"""The two things a project customises: how to call its AI, and what counts as good.

A plug-in is any class with the right method. Refer to it as "package.module:ClassName";
nothing in the core needs to change.
"""

from importlib import import_module
from typing import Any, Protocol, runtime_checkable

from parakh_ai.models import Case, Response, Score


@runtime_checkable
class Adapter(Protocol):
    """Connects Parakh-AI to one AI app."""

    def run(self, case: Case) -> Response: ...


@runtime_checkable
class Scorer(Protocol):
    """Checks one thing about a response. Return None when the check doesn't apply to the case."""

    name: str

    def score(self, case: Case, response: Response) -> Score | None: ...


class PluginError(ValueError):
    """The plug-in can't be found or doesn't have the right shape."""


def load_plugin(path: str, kind: type, **options: Any):
    """Import "package.module:ClassName", create it with `options` and check it is a `kind`."""
    module_name, separator, class_name = path.partition(":")
    if not (module_name and separator and class_name):
        raise PluginError(f"{path!r} should look like 'package.module:ClassName'")
    try:
        plugin_class = getattr(import_module(module_name), class_name)
    except (ImportError, AttributeError) as exc:
        raise PluginError(f"can't load {path!r}: {exc}") from exc
    plugin = plugin_class(**options)
    if not isinstance(plugin, kind):
        raise PluginError(f"{path!r} is not a valid {kind.__name__}")
    return plugin
