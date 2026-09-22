"""匿名化 LLM 配置加载：从 ./private/llm_config.json 读取指定 profile。

避免在脚本中硬编码 api_key。private/ 目录已加入 .gitignore。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LLM_CONFIG = ROOT / "private" / "llm_config.json"
DEFAULT_LLM_PROFILE = "deepseek_reasoner"


def load_llm_profile(config_path: str | Path | None = None, profile: str | None = None) -> dict[str, str]:
    path = Path(config_path) if config_path is not None else DEFAULT_LLM_CONFIG
    path = path.resolve()
    if not path.exists():
        raise FileNotFoundError(f"LLM config not found: {path}")

    profile = profile or DEFAULT_LLM_PROFILE
    config = json.loads(path.read_text(encoding="utf-8"))
    if profile not in config:
        raise KeyError(f"LLM profile '{profile}' not found in {path}")

    payload = config[profile]
    missing = [key for key in ("api_key", "base_url", "model_name") if not payload.get(key)]
    if missing:
        raise ValueError(f"LLM profile '{profile}' missing keys: {missing}")

    return {
        "api_key": str(payload["api_key"]),
        "base_url": str(payload["base_url"]),
        "model": str(payload["model_name"]),
    }
