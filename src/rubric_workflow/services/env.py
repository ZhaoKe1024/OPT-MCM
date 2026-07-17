from __future__ import annotations

import os
from pathlib import Path

from rubric_workflow.schemas.config import AppConfig, LLMConfig


def load_dotenv(path: str | Path = ".env") -> None:
    dotenv = Path(path)
    if not dotenv.exists():
        return
    for raw_line in dotenv.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_app_config(path: str | Path = ".env") -> AppConfig:
    load_dotenv(path)
    return AppConfig(
        llm=LLMConfig(
            base_url=os.environ.get("LLM_BASE_URL", ""),
            api_key=os.environ.get("LLM_API_KEY", ""),
            model=os.environ.get("LLM_MODEL", ""),
            timeout=int(os.environ.get("LLM_TIMEOUT", "45")),
            temperature=float(os.environ.get("LLM_TEMPERATURE", "0.0")),
            max_retries=int(os.environ.get("LLM_MAX_RETRIES", "0")),
        )
    )
