"""Loads the system prompts and user-message templates from backend/prompts/.

System prompts are static (and sent with prompt caching); every variable goes into
the user message via ``{{name}}`` placeholders.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.settings import BACKEND_DIR

PROMPTS_DIR = BACKEND_DIR / "prompts"
PROMPT_NAMES = ("normalise", "word_pack", "story", "gloss", "sentence_feedback")
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


@dataclass(frozen=True)
class Prompt:
    name: str
    system: str
    user_template: str

    @property
    def variables(self) -> set[str]:
        return set(_PLACEHOLDER.findall(self.user_template))

    def render_user(self, **values: str) -> str:
        missing = self.variables - values.keys()
        if missing:
            raise KeyError(f"{self.name}: missing template values {sorted(missing)}")
        return _PLACEHOLDER.sub(lambda m: values[m.group(1)], self.user_template)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").rstrip("\n")


@lru_cache
def load_prompts(directory: Path = PROMPTS_DIR) -> dict[str, Prompt]:
    return {
        name: Prompt(
            name=name,
            system=_read(directory / f"{name}.txt"),
            user_template=_read(directory / f"{name}.user.txt"),
        )
        for name in PROMPT_NAMES
    }
