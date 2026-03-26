from __future__ import annotations

import re

from src.runner.schemas import ScorerResult
from src.scorers.base import BaseScorer


class ExactMatchScorer(BaseScorer):
    """
    Exact string match scorer.

    Config options:
        case_sensitive (bool): Whether comparison is case-sensitive. Default False.
        normalize_whitespace (bool): Collapse runs of whitespace. Default True.
        strip (bool): Strip leading/trailing whitespace. Default True.
    """

    name = "exact_match"

    def _normalize(self, text: str) -> str:
        s = text
        if self.config.get("strip", True):
            s = s.strip()
        if self.config.get("normalize_whitespace", True):
            s = re.sub(r"\s+", " ", s)
        if not self.config.get("case_sensitive", False):
            s = s.lower()
        return s

    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(score=0.0, explanation="No expected output provided")

        norm_output = self._normalize(output)
        norm_expected = self._normalize(expected)
        match = norm_output == norm_expected

        return ScorerResult(
            score=1.0 if match else 0.0,
            explanation="Exact match" if match else f"Mismatch: got '{norm_output[:100]}', expected '{norm_expected[:100]}'",
        )
