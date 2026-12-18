"""Runtime configuration for the Masari agent backend."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def db_path() -> Path:
    raw = os.getenv("MASARI_DB", str(BASE_DIR / "data" / "masari.db"))
    p = Path(raw)
    if not p.is_absolute():
        p = (BASE_DIR / p).resolve()
    return p


def cors_origins() -> list[str]:
    raw = os.getenv("MASARI_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return [o.strip() for o in raw.split(",") if o.strip()]


def llm_settings() -> dict:
    return {
        "api_key": os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "",
        "base_url": (os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),
        "model": os.getenv("LLM_MODEL") or "gpt-4o-mini",
    }
