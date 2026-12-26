"""The host's reply shapes as TypeScript, generated from the models so they are written once.

``python -m carwatch.contract`` prints the file the extension imports (``extension/lib/generated/replies.ts``);
``make types`` writes it and a test fails when the committed file differs from what the models say.
"""

from __future__ import annotations

import inspect
import types
from datetime import datetime
from typing import Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel

from carwatch.models import (
    AdSummary,
    IngestResult,
    PriceChange,
    RunProgress,
    TaskFailure,
    WorkBatch,
    WorkStatus,
    WorkTask,
)

# Every model the host sends back or the worker sends in, in the order they are written.
REPLY_MODELS: tuple[type[BaseModel], ...] = (
    PriceChange,
    AdSummary,
    IngestResult,
    WorkTask,
    WorkBatch,
    TaskFailure,
    RunProgress,
    WorkStatus,
)

_PLAIN: dict[Any, str] = {int: "number", float: "number", str: "string", bool: "boolean", datetime: "string"}

_HEADER = """\
// Generated from service/src/carwatch/models.py by `make types` (python -m carwatch.contract). Do not edit:
// change the model and regenerate. A service test fails when this file and the models differ.
"""


def _ts(annotation: Any) -> str:
    """The TypeScript type of a field as it looks after ``model_dump(mode="json")``."""
    if annotation in _PLAIN:
        return _PLAIN[annotation]
    if annotation is type(None):
        return "null"
    if inspect.isclass(annotation) and issubclass(annotation, BaseModel):
        return annotation.__name__
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is Literal:
        return " | ".join(f"'{value}'" for value in args)
    if origin in (Union, types.UnionType):
        return " | ".join(_ts(arg) for arg in args)
    if origin is list:
        inner = _ts(args[0])
        return f"({inner})[]" if " | " in inner else f"{inner}[]"
    if origin is dict:
        return f"Record<{_ts(args[0])}, {_ts(args[1])}>"
    raise TypeError(f"no TypeScript type for {annotation!r}: teach carwatch.contract about it")


def _interface(model: type[BaseModel]) -> str:
    lines = []
    doc = inspect.cleandoc(model.__doc__ or "") if model.__doc__ and model.__doc__ != BaseModel.__doc__ else ""
    if doc:
        lines.append("/**")
        lines.extend(f" * {line}".rstrip() for line in doc.splitlines())
        lines.append(" */")
    lines.append(f"export interface {model.__name__} {{")
    lines.extend(f"  {name}: {_ts(field.annotation)};" for name, field in model.model_fields.items())
    lines.append("}")
    return "\n".join(lines)


def typescript() -> str:
    return _HEADER + "\n" + "\n\n".join(_interface(model) for model in REPLY_MODELS) + "\n"


if __name__ == "__main__":
    print(typescript(), end="")
