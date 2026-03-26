from __future__ import annotations

import logging

import numpy as np

from src.runner.schemas import ScorerResult
from src.scorers.base import BaseScorer

logger = logging.getLogger(__name__)

# Lazy-loaded model to avoid slow import at startup
_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        model_name = "all-MiniLM-L6-v2"
        logger.info("Loading sentence-transformers model: %s", model_name)
        _model = SentenceTransformer(model_name)
    return _model


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))


class SemanticSimilarityScorer(BaseScorer):
    """
    Cosine similarity using sentence-transformers embeddings.

    Config options:
        model_name (str): HuggingFace model for embeddings. Default "all-MiniLM-L6-v2".
        threshold (float): Score >= threshold counts as a match. Default 0.8.
    """

    name = "semantic_similarity"

    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(score=0.0, explanation="No expected output provided")

        model = _get_model()
        embeddings = model.encode([output, expected], normalize_embeddings=True)
        sim = cosine_similarity(embeddings[0], embeddings[1])
        sim = max(0.0, min(1.0, sim))  # clamp

        threshold = self.config.get("threshold", 0.8)
        above = sim >= threshold

        return ScorerResult(
            score=round(sim, 4),
            explanation=f"Cosine similarity: {sim:.4f} ({'above' if above else 'below'} threshold {threshold})",
        )
