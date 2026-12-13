"""The model-backed tasks (normalise, word pack, story), shared by the API and evals."""

from __future__ import annotations

import json
import unicodedata
from collections.abc import AsyncIterator, Sequence

from pydantic import BaseModel

from app.llm.client import LLM, CallStats, Event, Finaliser
from app.llm.ndjson import adapter_validator, model_validator
from app.llm.prompts import load_prompts
from app.llm.schemas import (
    PACK_LINE,
    STORY_LINE,
    Normalised,
    PackItem,
    PackMeta,
    StoryCheck,
    StoryParagraph,
    StoryTitle,
    marked_ids,
)
from app.settings import LanguagePair


def clean_user_text(text: str | None, max_chars: int) -> str:
    """Strip control characters and limit length (topic and situation inputs)."""
    if not text:
        return ""
    kept = "".join(
        " " if ch.isspace() else ch
        for ch in text
        if ch.isspace() or not unicodedata.category(ch).startswith("C")
    )
    return " ".join(kept.split())[:max_chars]


# --- normalise ---------------------------------------------------------------


async def normalise(
    llm: LLM, topic: str, situation: str | None, *, user_id: int | None = None
) -> tuple[Normalised | None, CallStats]:
    t = llm.tunables
    prompt = load_prompts()["normalise"]
    user = prompt.render_user(
        topic=clean_user_text(topic, t.topic_max_chars),
        situation_or_empty=clean_user_text(situation, t.topic_max_chars),
    )
    value, stats = await llm.complete_json(
        prompt=prompt,
        model=t.default_model,
        user_text=user,
        max_tokens=t.max_tokens.normalise,
        validate=model_validator(Normalised),
        endpoint="normalise",
        user_id=user_id,
    )
    return value if isinstance(value, Normalised) else None, stats


# --- word pack ---------------------------------------------------------------


def pack_finaliser(count: int, level: str, exclude: Sequence[str] = ()) -> Finaliser:
    excluded = {e.casefold() for e in exclude}

    def check(lines: list[BaseModel]) -> str | None:
        if not lines or not isinstance(lines[0], PackMeta):
            return "the first line must be the meta object"
        if any(isinstance(x, PackMeta) for x in lines[1:]):
            return "only one meta line is allowed"
        meta = lines[0]
        if meta.level != level:
            return f'meta.level must be "{level}"'
        items = [x for x in lines if isinstance(x, PackItem)]
        if len(items) != count:
            return f"expected exactly {count} item lines, got {len(items)}"
        ids = [i.id for i in items]
        if len(set(ids)) != len(ids):
            return "item ids must be unique"
        terms = [i.term.casefold() for i in items]
        if len(set(terms)) != len(terms):
            return "two items have the same term"
        if repeated := sorted({i.term for i in items if i.term.casefold() in excluded}):
            return f"these items were in exclude: {repeated}"
        return None

    return check


def pack_user_text(
    pair: LanguagePair,
    level: str,
    interpreted_as: str,
    situation: str | None,
    count: int,
    exclude: Sequence[str],
) -> str:
    return load_prompts()["word_pack"].render_user(
        target_language=pair.target,
        learner_language=pair.learner,
        level=level,
        interpreted_as=interpreted_as,
        situation_or_empty=situation or "",
        count=str(count),
        json_list_of_terms=json.dumps(list(exclude), ensure_ascii=False),
    )


def stream_pack(
    llm: LLM,
    *,
    pair: LanguagePair,
    level: str,
    interpreted_as: str,
    situation: str | None,
    count: int = 12,
    exclude: Sequence[str] = (),
    model: str | None = None,
    user_id: int | None = None,
) -> AsyncIterator[Event]:
    t = llm.tunables
    return llm.stream_lines(
        prompt=load_prompts()["word_pack"],
        model=model or t.model_for(pair, "pack"),
        user_text=pack_user_text(pair, level, interpreted_as, situation, count, exclude),
        max_tokens=t.max_tokens.pack,
        validate=adapter_validator(PACK_LINE),
        finalise=pack_finaliser(count, level, exclude),
        endpoint="packs",
        user_id=user_id,
    )


# --- story -------------------------------------------------------------------


MAX_UNMARKED_ITEMS = 1  # the app regenerates a story that misses 2 or more items


def story_finaliser(item_ids: Sequence[int] = ()) -> Finaliser:
    def check(lines: list[BaseModel]) -> str | None:
        if not lines or not isinstance(lines[0], StoryTitle):
            return "the first line must be the title object"
        paragraphs = [x for x in lines if isinstance(x, StoryParagraph)]
        if not paragraphs:
            return "the story has no paragraph lines"
        if not isinstance(lines[-1], StoryCheck):
            return "the last line must be the check object"
        if [p.n for p in paragraphs] != list(range(1, len(paragraphs) + 1)):
            return "paragraph numbers must be 1, 2, 3, ... in order"
        unmarked = sorted(set(item_ids) - marked_ids([p.text for p in paragraphs]))
        if len(unmarked) > MAX_UNMARKED_ITEMS:
            return (
                f"items {unmarked} do not appear as [[id|form]] markers in the paragraphs. "
                "Use every item and mark every use, e.g. [[3|verpasst]]; for a phrase or "
                "idiom, wrap the whole phrase in one marker"
            )
        return None

    return check


def stream_story(
    llm: LLM,
    *,
    pair: LanguagePair,
    level: str,
    interpreted_as: str,
    items: Sequence[PackItem],
    model: str | None = None,
    user_id: int | None = None,
) -> AsyncIterator[Event]:
    t = llm.tunables
    prompt = load_prompts()["story"]
    length = t.story_length_words[level]
    paragraphs = 4 if length <= 150 else 5
    user = prompt.render_user(
        target_language=pair.target,
        learner_language=pair.learner,
        level=level,
        interpreted_as=interpreted_as,
        length_words=str(length),
        json_list_of_id_and_term=json.dumps(
            [{"id": i.id, "term": i.term} for i in items], ensure_ascii=False
        ),
        item_count=str(len(items)),
        min_words=str(round(length * 0.9)),
        max_words=str(round(length * 1.1)),
        paragraphs=str(paragraphs),
        words_per_paragraph=str(round(length / paragraphs)),
    )
    return llm.stream_lines(
        prompt=prompt,
        model=model or t.model_for(pair, "story"),
        user_text=user,
        max_tokens=t.max_tokens.story,
        validate=adapter_validator(STORY_LINE),
        finalise=story_finaliser([i.id for i in items]),
        endpoint="stories",
        user_id=user_id,
    )
