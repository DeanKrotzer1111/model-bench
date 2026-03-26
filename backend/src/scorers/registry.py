from __future__ import annotations

from src.scorers.base import BaseScorer
from src.scorers.bleu import BLEUScorer
from src.scorers.exact import ExactMatchScorer
from src.scorers.llm_judge import LLMJudgeScorer
from src.scorers.rouge import ROUGEScorer
from src.scorers.similarity import SemanticSimilarityScorer

SCORER_REGISTRY: dict[str, type[BaseScorer]] = {
    "exact_match": ExactMatchScorer,
    "semantic_similarity": SemanticSimilarityScorer,
    "llm_judge": LLMJudgeScorer,
    "bleu": BLEUScorer,
    "rouge": ROUGEScorer,
}


def get_scorer(name: str, config: dict | None = None) -> BaseScorer:
    """Instantiate a scorer by name."""
    cls = SCORER_REGISTRY.get(name)
    if cls is None:
        raise ValueError(
            f"Unknown scorer: {name}. Available: {list(SCORER_REGISTRY.keys())}"
        )
    scorer_config = (config or {}).get(name, {}) if config else {}
    return cls(config=scorer_config)


def list_scorers() -> list[str]:
    return list(SCORER_REGISTRY.keys())
