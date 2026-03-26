"""Runner-specific schemas (kept thin; most Pydantic schemas live in datasets.schemas)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ScorerResult:
    """Return value from a single scorer invocation."""
    score: float
    explanation: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass
class DataPointResult:
    """Result for one datapoint across all scorers."""
    input: str
    expected_output: str | None
    actual_output: str | None
    scores: dict[str, ScorerResult] = field(default_factory=dict)
    error: str | None = None
    latency_ms: float | None = None
