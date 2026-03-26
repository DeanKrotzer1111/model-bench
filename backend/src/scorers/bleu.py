from __future__ import annotations

from src.runner.schemas import ScorerResult
from src.scorers.base import BaseScorer


class BLEUScorer(BaseScorer):
    """
    BLEU score using NLTK's sentence_bleu.

    Config options:
        max_n (int): Maximum n-gram order. Default 4.
    """

    name = "bleu"

    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(score=0.0, explanation="No expected output provided")

        from nltk.translate.bleu_score import SmoothingFunction, sentence_bleu

        reference_tokens = expected.strip().split()
        hypothesis_tokens = output.strip().split()

        if not reference_tokens or not hypothesis_tokens:
            return ScorerResult(score=0.0, explanation="Empty reference or hypothesis")

        max_n = self.config.get("max_n", 4)
        # Adjust weights based on max_n
        weights = tuple(1.0 / max_n for _ in range(max_n))

        smoothing = SmoothingFunction().method1
        try:
            bleu = sentence_bleu(
                [reference_tokens],
                hypothesis_tokens,
                weights=weights,
                smoothing_function=smoothing,
            )
        except Exception:
            bleu = 0.0

        bleu = round(bleu, 4)
        return ScorerResult(
            score=bleu,
            explanation=f"BLEU-{max_n} score: {bleu}",
        )
