from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------

class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None


class DatasetUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None


class DatasetOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    version_count: int = 0

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# DatasetVersion
# ---------------------------------------------------------------------------

class DatasetVersionCreate(BaseModel):
    description: str | None = None


class DatasetVersionOut(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    version: int
    description: str | None
    created_at: datetime
    datapoint_count: int = 0

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# DataPoint
# ---------------------------------------------------------------------------

class DataPointCreate(BaseModel):
    input: str
    expected_output: str | None = None
    metadata_: dict | None = Field(None, alias="metadata")
    split: str | None = None


class DataPointOut(BaseModel):
    id: uuid.UUID
    version_id: uuid.UUID
    input: str
    expected_output: str | None
    metadata_: dict | None = Field(None, alias="metadata")
    split: str | None

    model_config = {"from_attributes": True, "populate_by_name": True}


# ---------------------------------------------------------------------------
# Eval Run
# ---------------------------------------------------------------------------

class EvalConfigIn(BaseModel):
    dataset_id: uuid.UUID
    dataset_version: int | None = None
    model: str = "claude-sonnet-4-20250514"
    prompt_template: str = "{{input}}"
    scorer_names: list[str] = Field(default_factory=lambda: ["exact_match"])
    concurrency: int = 10
    provider: str = "claude"
    scorer_config: dict = Field(default_factory=dict)


class EvalRunOut(BaseModel):
    id: uuid.UUID
    dataset_version_id: uuid.UUID | None
    model: str
    prompt_template: str
    scorer_names: list[str]
    config: dict
    aggregate_scores: dict | None
    status: str
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvalResultOut(BaseModel):
    id: uuid.UUID
    eval_run_id: uuid.UUID
    datapoint_id: uuid.UUID | None
    input: str
    expected_output: str | None
    actual_output: str | None
    scores: dict
    error: str | None
    latency_ms: float | None

    model_config = {"from_attributes": True}


class EvalRunDetail(EvalRunOut):
    results: list[EvalResultOut] = []


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

class ComparisonRequest(BaseModel):
    run_ids: list[uuid.UUID] = Field(..., min_length=2, max_length=10)


class ComparisonRow(BaseModel):
    input: str
    expected_output: str | None
    outputs: dict[str, str | None]  # run_id -> output
    scores: dict[str, dict]  # run_id -> {scorer: score}


class ComparisonOut(BaseModel):
    runs: list[EvalRunOut]
    rows: list[ComparisonRow]
    aggregate: dict[str, dict]  # run_id -> {scorer: avg_score}


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------

class RegressionAlert(BaseModel):
    metric: str
    previous_score: float
    current_score: float
    delta: float
    threshold: float
    regressed: bool
