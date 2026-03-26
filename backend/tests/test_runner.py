from __future__ import annotations

import asyncio
import uuid

import pytest

from src.runner.schemas import DataPointResult, ScorerResult
from src.scorers.exact import ExactMatchScorer


class TestDataPointResult:
    def test_defaults(self):
        res = DataPointResult(input="hi", expected_output="hello", actual_output="hello")
        assert res.scores == {}
        assert res.error is None
        assert res.latency_ms is None

    def test_with_scores(self):
        res = DataPointResult(
            input="hi",
            expected_output="hello",
            actual_output="hello",
            scores={"exact_match": ScorerResult(score=1.0, explanation="ok")},
            latency_ms=42.5,
        )
        assert res.scores["exact_match"].score == 1.0
        assert res.latency_ms == 42.5


class TestMockProviderIntegration:
    """Test that MockProvider works correctly for engine testing."""

    @pytest.mark.asyncio
    async def test_mock_provider_default(self, mock_provider):
        result = await mock_provider.generate("anything")
        assert result == "mock output"
        assert mock_provider.call_log == ["anything"]

    @pytest.mark.asyncio
    async def test_mock_provider_custom_responses(self, mock_provider_factory):
        provider = mock_provider_factory(
            responses={"What is 2+2?": "4"},
            default="unknown",
        )
        assert await provider.generate("What is 2+2?") == "4"
        assert await provider.generate("other") == "unknown"

    @pytest.mark.asyncio
    async def test_mock_provider_with_scorer(self, mock_provider_factory):
        provider = mock_provider_factory(
            responses={"test": "expected answer"},
        )
        output = await provider.generate("test")

        scorer = ExactMatchScorer()
        result = await scorer.score(output=output, expected="expected answer")
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_concurrent_calls(self, mock_provider):
        """Verify concurrent calls work correctly."""
        prompts = [f"prompt_{i}" for i in range(20)]
        tasks = [mock_provider.generate(p) for p in prompts]
        results = await asyncio.gather(*tasks)
        assert len(results) == 20
        assert all(r == "mock output" for r in results)
        assert len(mock_provider.call_log) == 20
