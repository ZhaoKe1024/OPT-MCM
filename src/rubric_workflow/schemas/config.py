from __future__ import annotations

from pydantic import BaseModel


class LLMConfig(BaseModel):
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout: int = 45
    temperature: float = 0.0
    max_retries: int = 0

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)


class AppConfig(BaseModel):
    llm: LLMConfig = LLMConfig()
