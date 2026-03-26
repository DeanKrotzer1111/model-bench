from __future__ import annotations

import uuid
from collections import defaultdict

from fastapi import APIRouter, HTTPException

from src.alerts.regression import check_regression, get_score_history
from src.api.deps import DbSession
from src.datasets import service
from src.datasets.schemas import (
    ComparisonOut,
    ComparisonRequest,
    ComparisonRow,
    EvalRunOut,
    RegressionAlert,
)

router = APIRouter(prefix="/results", tags=["results"])


@router.post("/compare", response_model=ComparisonOut)
async def compare_runs(req: ComparisonRequest, session: DbSession):
    """Side-by-side comparison of multiple eval runs."""
    runs = await service.get_runs_for_comparison(session, req.run_ids)
    if len(runs) < 2:
        raise HTTPException(
            status_code=400,
            detail="Need at least 2 valid runs to compare",
        )

    # Build comparison rows keyed by input text
    input_map: dict[str, ComparisonRow] = {}
    for run in runs:
        run_id_str = str(run.id)
        for result in run.results:
            key = result.input
            if key not in input_map:
                input_map[key] = ComparisonRow(
                    input=result.input,
                    expected_output=result.expected_output,
                    outputs={},
                    scores={},
                )
            input_map[key].outputs[run_id_str] = result.actual_output
            input_map[key].scores[run_id_str] = result.scores

    # Aggregate scores per run
    aggregate: dict[str, dict] = {}
    for run in runs:
        aggregate[str(run.id)] = run.aggregate_scores or {}

    return ComparisonOut(
        runs=[EvalRunOut.model_validate(r) for r in runs],
        rows=list(input_map.values()),
        aggregate=aggregate,
    )


@router.get("/{run_id}/regression", response_model=list[RegressionAlert])
async def check_run_regression(
    run_id: uuid.UUID,
    session: DbSession,
    threshold: float | None = None,
):
    """Check if the given run has any metric regressions."""
    run = await service.get_eval_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Eval run not found")
    return await check_regression(session, run_id, threshold=threshold)


@router.get("/{run_id}/history", response_model=list[dict])
async def score_history(
    run_id: uuid.UUID,
    session: DbSession,
    limit: int = 20,
):
    """Get score history for the same dataset version + model."""
    run = await service.get_eval_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Eval run not found")
    if run.dataset_version_id is None:
        return []
    return await get_score_history(
        session, run.dataset_version_id, run.model, limit=limit
    )
