from __future__ import annotations

from src.runner.schemas import ScorerResult
from src.scorers.base import BaseScorer


class ROUGEScorer(BaseScorer):
    """
    ROUGE score (1, 2, L) using the rouge-score library.

    Config options:
        rouge_type (str): One of "rouge1", "rouge2", "rougeL". Default "rougeL".
        measure (str): "fmeasure", "precision", or "recall". Default "fmeasure".
    """

    name = "rouge"

    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(score=0.0, explanation="No expected output provided")

        from rouge_score import rouge_scorer

        rouge_type = self.config.get("rouge_type", "rougeL")
        measure = self.config.get("measure", "fmeasure")

        scorer = rouge_scorer.RougeScorer([rouge_type], use_stemmer=True)
        scores = scorer.score(expected, output)
        rouge_result = scores[rouge_type]

        score_value = getattr(rouge_result, measure, rouge_result.fmeasure)
        score_value = round(score_value, 4)

        return ScorerResult(
            score=score_value,
            explanation=(
                f"{rouge_type} {measure}: {score_value} "
                f"(P={rouge_result.precision:.4f} R={rouge_result.recall:.4f} F={rouge_result.fmeasure:.4f})"
            ),
        )
