"""A stand-in for AsyncAnthropic used by tests and `evals/run.py --mock`.

``responder(request) -> str | tuple[str, stop_reason]`` decides the reply text.
Streams are split into small chunks so line-splitting across chunk borders is exercised.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

Responder = Callable[[dict[str, Any]], "str | tuple[str, str]"]


def _usage(req: dict[str, Any], text: str, call_no: int) -> SimpleNamespace:
    system_tokens = sum(len(b["text"]) for b in req["system"]) // 4
    return SimpleNamespace(
        input_tokens=len(req["messages"][0]["content"]) // 4,
        output_tokens=max(1, len(text) // 4),
        cache_creation_input_tokens=system_tokens if call_no == 1 else 0,
        cache_read_input_tokens=0 if call_no == 1 else system_tokens,
    )


def _message(req: dict[str, Any], text: str, stop: str, call_no: int) -> SimpleNamespace:
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason=stop,
        usage=_usage(req, text, call_no),
        model=req["model"],
    )


class _Stream:
    def __init__(self, req: dict[str, Any], text: str, stop: str, call_no: int, delay: float):
        self._req, self._text, self._stop, self._n, self._delay = req, text, stop, call_no, delay
        self.current_message_snapshot = _message(req, "", stop, call_no)

    async def __aenter__(self) -> _Stream:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    @property
    async def text_stream(self) -> AsyncIterator[str]:
        for i in range(0, len(self._text), 17):
            if self._delay:
                await asyncio.sleep(self._delay)
            yield self._text[i : i + 17]

    async def get_final_message(self) -> SimpleNamespace:
        return _message(self._req, self._text, self._stop, self._n)


@dataclass
class _Messages:
    responder: Responder
    delay: float
    requests: list[dict[str, Any]] = field(default_factory=list)

    def _reply(self, req: dict[str, Any]) -> tuple[str, str]:
        self.requests.append(req)
        out = self.responder(req)
        return out if isinstance(out, tuple) else (out, "end_turn")

    def stream(self, **req: Any) -> _Stream:
        text, stop = self._reply(req)
        return _Stream(req, text, stop, len(self.requests), self.delay)

    async def create(self, **req: Any) -> SimpleNamespace:
        text, stop = self._reply(req)
        return _message(req, text, stop, len(self.requests))


class FakeAnthropic:
    def __init__(self, responder: Responder, delay: float = 0.0) -> None:
        self.messages = _Messages(responder, delay)
