from __future__ import annotations

import pytest

from src.scorers.exact import ExactMatchScorer
from src.scorers.bleu import BLEUScorer
from src.scorers.rouge import ROUGEScorer


# ---------------------------------------------------------------------------
# Exact Match
# ---------------------------------------------------------------------------

class TestExactMatchScorer:
    @pytest.mark.asyncio
    async def test_exact_match(self):
        scorer = ExactMatchScorer()
        result = await scorer.score(output="Hello World", expected="Hello World")
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_case_insensitive(self):
        scorer = ExactMatchScorer(config={"case_sensitive": False})
        result = await scorer.score(output="hello world", expected="Hello World")
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_case_sensitive(self):
        scorer = ExactMatchScorer(config={"case_sensitive": True})
        result = await scorer.score(output="hello world", expected="Hello World")
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_whitespace_normalization(self):
        scorer = ExactMatchScorer()
        result = await scorer.score(
            output="hello   world  ",
            expected="  hello world",
        )
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_mismatch(self):
        scorer = ExactMatchScorer()
        result = await scorer.score(output="foo", expected="bar")
        assert result.score == 0.0
        assert "Mismatch" in result.explanation

    @pytest.mark.asyncio
    async def test_no_expected(self):
        scorer = ExactMatchScorer()
        result = await scorer.score(output="foo")
        assert result.score == 0.0


# ---------------------------------------------------------------------------
# BLEU
# ---------------------------------------------------------------------------

class TestBLEUScorer:
    @pytest.mark.asyncio
    async def test_identical_strings(self):
        scorer = BLEUScorer()
        result = await scorer.score(
            output="the cat sat on the mat",
            expected="the cat sat on the mat",
        )
        assert result.score > 0.9

    @pytest.mark.asyncio
    async def test_different_strings(self):
        scorer = BLEUScorer()
        result = await scorer.score(
            output="completely unrelated text here",
            expected="the cat sat on the mat",
        )
        assert result.score < 0.3

    @pytest.mark.asyncio
    async def test_no_expected(self):
        scorer = BLEUScorer()
        result = await scorer.score(output="hello")
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_empty_output(self):
        scorer = BLEUScorer()
        result = await scorer.score(output="", expected="hello world")
        assert result.score == 0.0


# ---------------------------------------------------------------------------
# ROUGE
# ---------------------------------------------------------------------------

class TestROUGEScorer:
    @pytest.mark.asyncio
    async def test_identical_strings(self):
        scorer = ROUGEScorer(config={"rouge_type": "rougeL"})
        result = await scorer.score(
            output="the cat sat on the mat",
            expected="the cat sat on the mat",
        )
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_partial_overlap(self):
        scorer = ROUGEScorer(config={"rouge_type": "rouge1"})
        result = await scorer.score(
            output="the cat sat on a rug",
            expected="the cat sat on the mat",
        )
        assert 0.3 < result.score < 1.0

    @pytest.mark.asyncio
    async def test_no_expected(self):
        scorer = ROUGEScorer()
        result = await scorer.score(output="hello")
        assert result.score == 0.0
