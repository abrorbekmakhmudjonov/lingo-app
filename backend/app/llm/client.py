"""Claude calls: prompt-cached system prompts, NDJSON streaming, validate + retry once.

Every call logs one structured record (user id, endpoint, model, tokens, cache hit,
latency, cost). Message text is never logged.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

import anthropic
from pydantic import BaseModel

from app.llm.ndjson import LineError, LineSplitter, Validator, parse_line, parse_single_object
from app.llm.prompts import Prompt
from app.settings import Tunables

log = logging.getLogger("lingo.ai")

RETRY_SUFFIX = (
    "\n\nYour previous reply could not be used: {error}\n"
    "Reply again from the beginning and follow the output format exactly."
)


# --- events ------------------------------------------------------------------


@dataclass
class CallStats:
    endpoint: str
    model: str
    user_id: int | None = None
    attempts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    first_line_ms: float | None = None
    total_ms: float = 0.0
    cost_usd: float = 0.0
    stop_reason: str | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def cache_hit(self) -> bool:
        return self.cache_read_tokens > 0

    def to_log(self) -> dict[str, Any]:
        d = asdict(self)
        d["cache"] = "hit" if self.cache_hit else "miss"
        d["errors"] = len(self.errors)  # error text may quote model output; log only the count
        return d


@dataclass
class Line:
    value: BaseModel


@dataclass
class Reset:
    """The attempt so far was invalid; discard lines received since the previous Reset."""

    reason: str


@dataclass
class Failed:
    reason: str


@dataclass
class Done:
    stats: CallStats


Event = Line | Reset | Failed | Done

# Called with every validated line of a finished attempt; returns an error message
# when the whole output is unusable (e.g. wrong item count), else None.
Finaliser = Callable[[list[BaseModel]], str | None]


class StreamFactory(Protocol):
    """The subset of AsyncAnthropic we use, so tests can inject a fake."""

    @property
    def messages(self) -> Any: ...


# --- helpers -----------------------------------------------------------------


def _cost(tunables: Tunables, model: str, stats: CallStats) -> float:
    price = tunables.pricing_per_mtok.get(model)
    if price is None:
        return 0.0
    return (
        stats.input_tokens * price.input
        + stats.output_tokens * price.output
        + stats.cache_write_tokens * price.cache_write
        + stats.cache_read_tokens * price.cache_read
    ) / 1_000_000


def _add_usage(stats: CallStats, usage: Any) -> None:
    if usage is None:
        return
    stats.input_tokens += getattr(usage, "input_tokens", 0) or 0
    stats.output_tokens += getattr(usage, "output_tokens", 0) or 0
    stats.cache_read_tokens += getattr(usage, "cache_read_input_tokens", 0) or 0
    stats.cache_write_tokens += getattr(usage, "cache_creation_input_tokens", 0) or 0


def _text_of(message: Any) -> str:
    return "".join(b.text for b in message.content if getattr(b, "type", None) == "text")


class LLM:
    def __init__(self, client: StreamFactory, tunables: Tunables) -> None:
        self.client = client
        self.tunables = tunables

    def _request(
        self, prompt: Prompt, model: str, user_text: str, max_tokens: int
    ) -> dict[str, Any]:
        params = self.tunables.model_params.get(model)
        req: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "system": [
                {"type": "text", "text": prompt.system, "cache_control": {"type": "ephemeral"}}
            ],
            "messages": [{"role": "user", "content": user_text}],
        }
        if params:
            if params.thinking is not None:
                req["thinking"] = params.thinking
            if params.output_config is not None:
                req["output_config"] = params.output_config
            if params.extra_body:
                req["extra_body"] = params.extra_body
            if params.betas:
                req["extra_headers"] = {"anthropic-beta": ",".join(params.betas)}
        return req

    def _finish(self, stats: CallStats, started: float) -> None:
        stats.total_ms = round((time.perf_counter() - started) * 1000, 1)
        stats.cost_usd = round(_cost(self.tunables, stats.model, stats), 6)
        log.info("ai_call %s", json.dumps(stats.to_log()))

    # -- streaming NDJSON ------------------------------------------------------

    async def stream_lines(
        self,
        *,
        prompt: Prompt,
        model: str,
        user_text: str,
        max_tokens: int,
        validate: Validator,
        finalise: Finaliser | None = None,
        endpoint: str,
        user_id: int | None = None,
    ) -> AsyncIterator[Event]:
        stats = CallStats(endpoint=endpoint, model=model, user_id=user_id)
        started = time.perf_counter()
        text = user_text

        for attempt in (1, 2):
            stats.attempts = attempt
            stats.stop_reason = None
            error: LineError | None = None
            lines: list[BaseModel] = []
            splitter = LineSplitter()
            line_no = 0
            try:
                async with self.client.messages.stream(
                    **self._request(prompt, model, text, max_tokens)
                ) as stream:
                    try:
                        async for chunk in stream.text_stream:
                            for raw in splitter.feed(chunk):
                                line_no += 1
                                value = parse_line(raw, validate, line_no)
                                if stats.first_line_ms is None:
                                    stats.first_line_ms = round(
                                        (time.perf_counter() - started) * 1000, 1
                                    )
                                lines.append(value)
                                yield Line(value)
                        final = await stream.get_final_message()
                        _add_usage(stats, final.usage)
                        stats.stop_reason = final.stop_reason
                        if final.stop_reason == "refusal":
                            stats.errors.append("refusal")
                            self._finish(stats, started)
                            yield Failed("refusal")
                            return
                        for raw in splitter.flush():
                            line_no += 1
                            value = parse_line(raw, validate, line_no)
                            if stats.first_line_ms is None:
                                stats.first_line_ms = round(
                                    (time.perf_counter() - started) * 1000, 1
                                )
                            lines.append(value)
                            yield Line(value)
                        if final.stop_reason == "max_tokens":
                            raise LineError("output was cut off at max_tokens", line_no)
                        if finalise and (msg := finalise(lines)):
                            raise LineError(msg, line_no)
                    except LineError:
                        snapshot = getattr(stream, "current_message_snapshot", None)
                        if snapshot is not None and stats.stop_reason is None:
                            _add_usage(stats, snapshot.usage)
                        raise
            except LineError as exc:
                error = exc
            except anthropic.APIError as exc:
                stats.errors.append(type(exc).__name__)
                self._finish(stats, started)
                yield Failed(f"api_error:{type(exc).__name__}")
                return

            if error is None:
                self._finish(stats, started)
                yield Done(stats)
                return

            stats.errors.append(error.feedback())
            if attempt == 1:
                yield Reset(error.feedback())
                text = user_text + RETRY_SUFFIX.format(error=error.feedback())
                stats.first_line_ms = None

        self._finish(stats, started)
        yield Failed("invalid_output")

    # -- single JSON object ------------------------------------------------------

    async def complete_json(
        self,
        *,
        prompt: Prompt,
        model: str,
        user_text: str,
        max_tokens: int,
        validate: Validator,
        endpoint: str,
        user_id: int | None = None,
    ) -> tuple[BaseModel | None, CallStats]:
        stats = CallStats(endpoint=endpoint, model=model, user_id=user_id)
        started = time.perf_counter()
        text = user_text
        for attempt in (1, 2):
            stats.attempts = attempt
            try:
                msg = await self.client.messages.create(
                    **self._request(prompt, model, text, max_tokens)
                )
            except anthropic.APIError as exc:
                stats.errors.append(type(exc).__name__)
                break
            _add_usage(stats, msg.usage)
            stats.stop_reason = msg.stop_reason
            if msg.stop_reason == "refusal":
                stats.errors.append("refusal")
                break
            try:
                if msg.stop_reason == "max_tokens":
                    raise LineError("output was cut off at max_tokens", 1)
                value = parse_single_object(_text_of(msg), validate)
            except LineError as exc:
                stats.errors.append(exc.feedback())
                text = user_text + RETRY_SUFFIX.format(error=exc.feedback())
                continue
            stats.first_line_ms = round((time.perf_counter() - started) * 1000, 1)
            self._finish(stats, started)
            return value, stats
        self._finish(stats, started)
        return None, stats
