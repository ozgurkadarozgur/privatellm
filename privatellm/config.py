from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv


def load_env() -> None:
    """Load environment variables.

    Tries, in order:
    1) ENV_PATH (if set)
    2) .env in the current working directory
    3) fall back to default python-dotenv discovery (walk up from CWD)
    """

    candidates: list[str] = []

    env_path_override = os.getenv("ENV_PATH", "").strip()
    if env_path_override:
        candidates.append(env_path_override)

    candidates.append(os.path.join(os.getcwd(), ".env"))

    for path in candidates:
        if path and os.path.exists(path):
            load_dotenv(dotenv_path=path, override=False)
            return

    load_dotenv(override=False)


@dataclass(frozen=True)
class Settings:
    api_key: str
    model: str = "gpt-4.1-mini"
    max_output_tokens: int = 800
    temperature: float = 0.6
    timeout_s: float = 60.0
    article_prompt_path: Optional[str] = None
    database_url: Optional[str] = None
    # When exporting an Astro blog, this becomes the deployed site base URL.
    # Example: https://localllm-9h1.pages.dev/
    astro_site_url: Optional[str] = None

    @staticmethod
    def from_env() -> "Settings":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "Missing OPENAI_API_KEY environment variable. "
                "Set it in your shell or add it to a .env in the repo root."
            )
        article_prompt_path = os.getenv("ARTICLE_PROMPT_PATH", "").strip() or None
        database_url = os.getenv("DATABASE_URL", "").strip() or None
        astro_site_url = os.getenv("ASTRO_SITE_URL", "").strip() or None
        return Settings(
            api_key=api_key,
            article_prompt_path=article_prompt_path,
            database_url=database_url,
            astro_site_url=astro_site_url,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor (useful later for FastAPI dependency injection)."""

    return Settings.from_env()
