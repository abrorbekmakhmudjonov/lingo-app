"""App settings.

Non-secret tuning (models, max_tokens, limits, voices, pricing) lives in
``backend/settings.json`` so it can change without code changes. Secrets come only
from environment variables (or a ``.env`` file at the repo root, which is gitignored).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
SETTINGS_JSON = Path(BACKEND_DIR / "settings.json")

Level = str  # "A1-A2" | "B1-B2" | "C1-C2"
LEVELS: tuple[str, ...] = ("A1-A2", "B1-B2", "C1-C2")


class LanguagePair(BaseModel):
    target: str
    learner: str

    @property
    def key(self) -> str:
        return f"{self.target}->{self.learner}"


class Price(BaseModel):
    input: float
    output: float
    cache_write: float
    cache_read: float


class ModelParams(BaseModel):
    thinking: dict[str, Any] | None = None
    output_config: dict[str, Any] | None = None
    betas: list[str] = Field(default_factory=list)
    extra_body: dict[str, Any] = Field(default_factory=dict)


class MaxTokens(BaseModel):
    pack: int = 4000
    story: int = 2500
    gloss: int = 300
    normalise: int = 150
    sentence_feedback: int = 500


class Tunables(BaseModel):
    default_model: str = "claude-haiku-5-5"
    strong_model: str = "claude-sonnet-5-5"
    strong_model_pairs: list[LanguagePair] = Field(default_factory=list)
    language_pairs: list[LanguagePair] = Field(default_factory=list)
    max_tokens: MaxTokens = Field(default_factory=MaxTokens)
    model_params: dict[str, ModelParams] = Field(default_factory=dict)
    pricing_per_mtok: dict[str, Price] = Field(default_factory=dict)
    story_length_words: dict[str, int] = Field(default_factory=dict)
    daily_limits: dict[str, int] = Field(default_factory=dict)
    voices: dict[str, str] = Field(default_factory=dict)
    topic_max_chars: int = 80

    def model_for(self, pair: LanguagePair, task: str) -> str:
        """Packs and stories for a pair in strong_model_pairs use the strong model."""
        if task in ("pack", "story") and any(
            p.target == pair.target and p.learner == pair.learner for p in self.strong_model_pairs
        ):
            return self.strong_model
        return self.default_model


class Secrets(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    anthropic_api_key: SecretStr | None = None
    telegram_bot_token: SecretStr | None = None


def load_tunables(path: Path = SETTINGS_JSON) -> Tunables:
    return Tunables.model_validate(json.loads(path.read_text(encoding="utf-8")))


@lru_cache
def get_tunables() -> Tunables:
    return load_tunables()


@lru_cache
def get_secrets() -> Secrets:
    return Secrets()
