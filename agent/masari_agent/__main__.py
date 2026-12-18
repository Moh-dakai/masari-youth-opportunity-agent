"""Run Masari API with `uv run python -m masari_agent`."""
from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("masari_agent.api:app", host=host, port=port, reload=bool(os.getenv("RELOAD")))


if __name__ == "__main__":
    main()
