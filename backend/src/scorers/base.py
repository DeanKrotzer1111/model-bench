from __future__ import annotations

import abc

from src.runner.schemas import ScorerResult


class BaseScorer(abc.ABC):
    """Abstract base class for all scorers."""

    name: str = "base"

    def __init__(self, config: dict | None = None):
        self.config = config or {}

    @abc.abstractmethod
    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        """
        Score a single model output.

        Args:
            output: The model's generated text.
            expected: The ground-truth expected output (may be None).
            input_text: The original input prompt (for context).

        Returns:
            ScorerResult with score in [0, 1] and an explanation string.
        """
        ...
