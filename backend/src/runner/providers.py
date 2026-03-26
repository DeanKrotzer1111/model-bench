from __future__ import annotations

import abc
import time
from typing import Any

import httpx

from src.config.settings import get_settings


class ModelProvider(abc.ABC):
    """Base interface for an LLM provider."""

    @abc.abstractmethod
    async def generate(self, prompt: str, **kwargs: Any) -> str:
        ...

    @abc.abstractmethod
    async def close(self) -> None:
        ...


# ---------------------------------------------------------------------------
# Claude (Anthropic)
# ---------------------------------------------------------------------------

class ClaudeProvider(ModelProvider):
    def __init__(self, model: str | None = None, api_key: str | None = None):
        settings = get_settings()
        self.model = model or settings.default_model
        self.api_key = api_key or settings.anthropic_api_key
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url="https://api.anthropic.com",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                timeout=120.0,
            )
        return self._client

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        client = await self._get_client()
        max_tokens = kwargs.get("max_tokens", 2048)
        temperature = kwargs.get("temperature", 0.0)
        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system := kwargs.get("system"):
            body["system"] = system

        resp = await client.post("/v1/messages", json=body)
        resp.raise_for_status()
        data = resp.json()
        return data["content"][0]["text"]

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------

class OpenAIProvider(ModelProvider):
    def __init__(self, model: str = "gpt-4o", api_key: str | None = None):
        settings = get_settings()
        self.model = model
        self.api_key = api_key or settings.openai_api_key
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url="https://api.openai.com",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )
        return self._client

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        client = await self._get_client()
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": kwargs.get("max_tokens", 2048),
            "temperature": kwargs.get("temperature", 0.0),
        }
        resp = await client.post("/v1/chat/completions", json=body)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# ---------------------------------------------------------------------------
# Ollama (local models)
# ---------------------------------------------------------------------------

class OllamaProvider(ModelProvider):
    def __init__(self, model: str = "llama3", base_url: str | None = None):
        settings = get_settings()
        self.model = model
        self.base_url = base_url or settings.ollama_base_url
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url, timeout=300.0
            )
        return self._client

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        client = await self._get_client()
        body = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", 0.0),
            },
        }
        resp = await client.post("/api/generate", json=body)
        resp.raise_for_status()
        data = resp.json()
        return data["response"]

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

PROVIDERS: dict[str, type[ModelProvider]] = {
    "claude": ClaudeProvider,
    "openai": OpenAIProvider,
    "ollama": OllamaProvider,
}


def get_provider(name: str, model: str | None = None, **kwargs) -> ModelProvider:
    """Instantiate a provider by name."""
    cls = PROVIDERS.get(name)
    if cls is None:
        raise ValueError(f"Unknown provider: {name}. Available: {list(PROVIDERS.keys())}")
    if model:
        return cls(model=model, **kwargs)
    return cls(**kwargs)
