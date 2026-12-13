"""Canned replies for `run.py --mock`, so the pipeline can be exercised without an API key.

The content is placeholder text, not real teaching material.
"""

from __future__ import annotations

import json
import random
import re
from typing import Any

KINDS = ["word", "collocation", "phrase", "idiom", "phrasal_verb"]


def _field(content: str, name: str) -> str:
    m = re.search(rf"^{name}: (.*)$", content, re.M)
    return m.group(1).strip() if m else ""


def _slug(text: str) -> str:
    text = text.lower().replace("shoping", "shopping").replace("traveling", "travel")
    return re.sub(r"[^a-z]+", "-", text).strip("-") or "general"


def responder(req: dict[str, Any]) -> str:
    system = req["system"][0]["text"]
    content = req["messages"][0]["content"]
    rnd = random.Random(content)

    if system.startswith("You normalise"):
        topic, situation = _field(content, "topic"), _field(content, "situation")
        return json.dumps(
            {
                "ok": True,
                "topic_slug": _slug(topic),
                "situation_slug": _slug(situation) if situation else None,
                "interpreted_as": f"{topic.title()}: {situation}" if situation else topic.title(),
                "reason": None,
            }
        )

    if system.startswith("You are the content engine"):
        count, level = int(_field(content, "count")), _field(content, "level")
        topic = _field(content, "topic")
        lines = [
            {
                "type": "meta",
                "ok": True,
                "topic_slug": _slug(topic.split(":")[0]),
                "interpreted_as": topic,
                "level": level,
            }
        ]
        for i in range(1, count + 1):
            lines.append(
                {
                    "type": "item",
                    "id": i,
                    "kind": rnd.choice(KINDS),
                    "term": f"Mockwort {i}",
                    "grammar": "das Mockwort, die Mockwörter",
                    "translit": None,
                    "translation": f"mock word {i}",
                    "meaning": "placeholder item from mock mode",
                    "register": "neutral",
                    "example": f"Hier steht das Mockwort {i} im Satz.",
                    "example_translation": f"Here mock word {i} is in a sentence.",
                }
            )
        return "\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n"

    if system.startswith("You write short graded-reader"):
        items = json.loads(_field(content, "items"))
        used = [it for it in items if rnd.random() > 0.05]
        paras = [used[i::4] for i in range(4)]
        lines: list[dict[str, Any]] = [
            {"type": "title", "text": "Ein Mocktag", "translation": "A mock day"}
        ]
        for n, group in enumerate(paras, 1):
            marked = " ".join(f"Sie sagt [[{it['id']}|{it['term']}]]." for it in group)
            lines.append(
                {
                    "type": "paragraph",
                    "n": n,
                    "text": f"Absatz {n}. {marked}",
                    "translation": f"Paragraph {n}.",
                }
            )
        lines.append(
            {
                "type": "check",
                "used_ids": [it["id"] for it in used],
                "missing_ids": [it["id"] for it in items if it not in used],
            }
        )
        return "\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n"

    raise ValueError("mock: unknown prompt")
