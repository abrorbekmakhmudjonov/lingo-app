"""Pydantic models for every line/object the model is allowed to return."""

from __future__ import annotations

import re
import warnings
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- normalise ---------------------------------------------------------------


class Normalised(_Strict):
    ok: bool
    topic_slug: str | None
    situation_slug: str | None
    interpreted_as: str | None = None
    reason: str | None = None


# --- word pack ---------------------------------------------------------------


class PackMeta(_Strict):
    type: Literal["meta"]
    ok: bool
    topic_slug: str
    interpreted_as: str
    level: Literal["A1-A2", "B1-B2", "C1-C2"]


# "register" is the field name the prompt uses; it shadows a deprecated BaseModel method.
warnings.filterwarnings("ignore", 'Field name "register"', UserWarning)


class PackItem(_Strict):
    type: Literal["item"]
    id: int = Field(ge=1)
    kind: Literal["word", "collocation", "phrase", "idiom", "phrasal_verb"]
    term: str = Field(min_length=1)
    grammar: str | None
    translit: str | None
    translation: str = Field(min_length=1)
    meaning: str
    register: Literal["neutral", "formal", "informal", "slang"]
    example: str = Field(min_length=1)
    example_translation: str = Field(min_length=1)


PackLine = Annotated[PackMeta | PackItem, Field(discriminator="type")]
PACK_LINE = TypeAdapter(PackLine)


# --- story -------------------------------------------------------------------


class StoryTitle(_Strict):
    type: Literal["title"]
    text: str
    translation: str


class StoryParagraph(_Strict):
    type: Literal["paragraph"]
    n: int = Field(ge=1)
    text: str
    translation: str


class StoryCheck(_Strict):
    type: Literal["check"]
    used_ids: list[int]
    missing_ids: list[int]


StoryLine = Annotated[StoryTitle | StoryParagraph | StoryCheck, Field(discriminator="type")]
STORY_LINE = TypeAdapter(StoryLine)

MARKER = re.compile(r"\[\[(\d+)\|([^\]]+)\]\]")


def marked_ids(paragraphs: list[str]) -> set[int]:
    return {int(m.group(1)) for text in paragraphs for m in MARKER.finditer(text)}


def word_count(paragraphs: list[str]) -> int:
    plain = [MARKER.sub(lambda m: m.group(2), p) for p in paragraphs]
    return sum(len(p.split()) for p in plain)


# --- gloss / sentence feedback ---------------------------------------------


class Gloss(_Strict):
    lemma: str
    part_of_speech: str
    translation: str
    meaning_in_context: str
    grammar_note: str | None


class SentenceFeedback(_Strict):
    verdict: Literal["correct", "minor", "incorrect"]
    item_used: bool
    corrected: str
    explanation: str
    better_alternative: str | None
