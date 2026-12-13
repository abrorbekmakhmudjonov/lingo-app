"""Incremental NDJSON handling for model streams."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, TypeAdapter, ValidationError


class LineError(ValueError):
    """A model output line that is not valid JSON or does not match its schema."""

    def __init__(self, message: str, line_no: int) -> None:
        super().__init__(message)
        self.line_no = line_no

    def feedback(self) -> str:
        return f"line {self.line_no}: {self}"


class LineSplitter:
    """Splits arbitrary text chunks into complete lines.

    Text after the last newline is held back until more text or ``flush()`` arrives.
    Blank lines are dropped; surrounding whitespace is stripped.
    """

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, chunk: str) -> list[str]:
        self._buf += chunk
        *complete, self._buf = self._buf.split("\n")
        return [line.strip() for line in complete if line.strip()]

    def flush(self) -> list[str]:
        rest, self._buf = self._buf.strip(), ""
        return [rest] if rest else []


Validator = Callable[[Any], BaseModel]


def adapter_validator(adapter: TypeAdapter[Any]) -> Validator:
    return lambda obj: adapter.validate_python(obj)


def model_validator(model: type[BaseModel]) -> Validator:
    return model.model_validate


def parse_line(line: str, validate: Validator, line_no: int) -> BaseModel:
    try:
        obj = json.loads(line)
    except json.JSONDecodeError as exc:
        raise LineError(f"not valid JSON ({exc.msg}): {line[:120]!r}", line_no) from exc
    try:
        return validate(obj)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['msg']}"
            for e in exc.errors()[:5]
        )
        raise LineError(f"schema error: {details}", line_no) from exc


def parse_single_object(text: str, validate: Validator) -> BaseModel:
    """For prompts that must reply with exactly one JSON object."""
    return parse_line(text.strip(), validate, line_no=1)
