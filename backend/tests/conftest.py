from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from src.runner.providers import ModelProvider


@pytest.fixture(scope="session")
def event_loop():
    """Use a single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


class MockProvider(ModelProvider):
    """Deterministic model provider for tests."""

    def __init__(self, responses: dict[str, str] | None = None, default: str = "mock output"):
        self.responses = responses or {}
        self.default = default
        self.call_log: list[str] = []

    async def generate(self, prompt: str, **kwargs) -> str:
        self.call_log.append(prompt)
        return self.responses.get(prompt, self.default)

    async def close(self) -> None:
        pass


@pytest.fixture
def mock_provider():
    return MockProvider()


@pytest.fixture
def mock_provider_factory():
    """Factory that returns a new MockProvider each time."""
    def factory(responses: dict[str, str] | None = None, default: str = "mock output"):
        return MockProvider(responses=responses, default=default)
    return factory
