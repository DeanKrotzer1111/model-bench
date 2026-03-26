from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from src.api.deps import DbSession
from src.datasets import service
from src.datasets.schemas import EvalConfigIn, EvalRunDetail, EvalRunOut
from src.runner.engine import EvalEngine
from src.scorers.registry import list_scorers

router = APIRouter(prefix="/evals", tags=["evals"])


@router.get("/scorers", response_model=list[str])
async def get_available_scorers():
    """List all registered scorer names."""
    return list_scorers()


@router.post("", response_model=EvalRunOut, status_code=201)
async def start_eval(
    config: EvalConfigIn,
    session: DbSession,
    background_tasks: BackgroundTasks,
):
    """
    Start an eval run. The run executes synchronously for now
    (the request blocks until complete). For large datasets,
    consider running async via background tasks.
    """
    engine = EvalEngine(session=session, config=config)
    try:
        run = await engine.run()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return EvalRunOut.model_validate(run)


@router.get("", response_model=list[EvalRunOut])
async def list_eval_runs(
    session: DbSession,
    dataset_id: uuid.UUID | None = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    runs = await service.list_eval_runs(session, dataset_id=dataset_id, limit=limit, offset=offset)
    return [EvalRunOut.model_validate(r) for r in runs]


@router.get("/{run_id}", response_model=EvalRunDetail)
async def get_eval_run(run_id: uuid.UUID, session: DbSession):
    run = await service.get_eval_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Eval run not found")
    return EvalRunDetail.model_validate(run)
