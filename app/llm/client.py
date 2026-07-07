"""Thin structured-output LLM client.

Auto-detects the provider from configured API keys (Anthropic first, then
OpenAI).  Every call returns a validated Pydantic model or ``None``; agents
treat ``None`` as a signal to use their deterministic fallback so the whole
platform keeps working without any API key or network access.
"""
import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import Settings

logger = logging.getLogger(__name__)
TModel = TypeVar("TModel", bound=BaseModel)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        if settings.anthropic_api_key:
            self.provider: str | None = "anthropic"
        elif settings.openai_api_key:
            self.provider = "openai"
        else:
            self.provider = None

    @property
    def available(self) -> bool:
        return self.provider is not None

    async def structured(
        self,
        system: str,
        user: str,
        schema: type[TModel],
    ) -> TModel | None:
        """Run one structured completion; return None on any failure."""
        if not self.available:
            return None
        try:
            if self.provider == "anthropic":
                payload = await self._call_anthropic(system, user, schema)
            else:
                payload = await self._call_openai(system, user, schema)
            return schema.model_validate(payload)
        except Exception as error:  # noqa: BLE001 - degrade to deterministic agent
            logger.warning("LLM structured call failed (%s); using fallback.", error)
            return None

    async def _call_anthropic(self, system: str, user: str, schema: type[BaseModel]) -> dict:
        tool_name = f"emit_{schema.__name__.lower()}"
        body = {
            "model": self.settings.anthropic_model,
            "max_tokens": self.settings.llm_max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "tools": [
                {
                    "name": tool_name,
                    "description": f"Emit the {schema.__name__} result.",
                    "input_schema": schema.model_json_schema(),
                }
            ],
            "tool_choice": {"type": "tool", "name": tool_name},
        }
        headers = {
            "x-api-key": self.settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
        }
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(ANTHROPIC_URL, json=body, headers=headers)
            response.raise_for_status()
        for block in response.json()["content"]:
            if block["type"] == "tool_use":
                return block["input"]
        raise ValueError("Anthropic response contained no tool_use block")

    async def _call_openai(self, system: str, user: str, schema: type[BaseModel]) -> dict:
        body = {
            "model": self.settings.openai_model,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": f"{user}\n\nRespond with JSON matching this schema:\n"
                    f"{json.dumps(schema.model_json_schema())}",
                },
            ],
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(OPENAI_URL, json=body, headers=headers)
            response.raise_for_status()
        return json.loads(response.json()["choices"][0]["message"]["content"])
