import json

import pytest

from app.settings import load_tunables

META = {
    "type": "meta",
    "ok": True,
    "topic_slug": "travel",
    "interpreted_as": "Travel: at the airport",
    "level": "B1-B2",
}


def item(i: int, term: str | None = None) -> dict:
    return {
        "type": "item",
        "id": i,
        "kind": "word",
        "term": term or f"Wort{i}",
        "grammar": "das Wort, die Wörter",
        "translit": None,
        "translation": f"word {i}",
        "meaning": "a word",
        "register": "neutral",
        "example": f"Das ist Wort{i}.",
        "example_translation": f"This is word {i}.",
    }


def pack_text(n: int) -> str:
    lines = [META] + [item(i) for i in range(1, n + 1)]
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n"


@pytest.fixture
def tunables():
    return load_tunables()
