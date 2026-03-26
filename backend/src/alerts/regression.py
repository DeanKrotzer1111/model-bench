from __future__ import annotations

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.datasets.models import EvalRun
from src.datasets.schemas import RegressionAlert

logger = logging.getLogger(__name__)


async def check_regression(
    session: AsyncSession,
    current_run_id: uuid.UUID,
    threshold: float | None = None,
) -> list[RegressionAlert]:
    """
    Compare the current eval run's aggregate scores to the most recent
    *completed* run on the same dataset version + model + prompt template.

    Returns a list of regression alerts (one per metric that regressed).
    """
    settings = get_settings()
    threshold = threshold if threshold is not None else settings.regression_threshold

    # Load current run
    current = await session.get(EvalRun, current_run_id)
    if current is None or current.aggregate_scores is None:
        return []

    # Find the most recent previous completed run with the same signature
    stmt = (
        select(EvalRun)
        .where(
            EvalRun.dataset_version_id == current.dataset_version_id,
            EvalRun.model == current.model,
            EvalRun.prompt_template == current.prompt_template,
            EvalRun.status == "completed",
            EvalRun.id != current.id,
        )
        .order_by(EvalRun.completed_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    previous = result.scalar_one_or_none()

    if previous is None or previous.aggregate_scores is None:
        logger.info("No previous run found for comparison")
        return []

    # Compare each metric
    alerts: list[RegressionAlert] = []
    for metric_name, current_data in current.aggregate_scores.items():
        if metric_name.startswith("_"):
            continue  # skip internal metrics like _latency

        current_score = current_data.get("mean")
        if current_score is None:
            continue

        previous_data = previous.aggregate_scores.get(metric_name)
        if previous_data is None:
            continue

        previous_score = previous_data.get("mean")
        if previous_score is None:
            continue

        delta = current_score - previous_score
        regressed = delta < -threshold

        if regressed:
            logger.warning(
                "Regression detected for %s: %.4f -> %.4f (delta=%.4f, threshold=%.4f)",
                metric_name,
                previous_score,
                current_score,
                delta,
                threshold,
            )

        alerts.append(
            RegressionAlert(
                metric=metric_name,
                previous_score=round(previous_score, 4),
                current_score=round(current_score, 4),
                delta=round(delta, 4),
                threshold=threshold,
                regressed=regressed,
            )
        )

    return alerts


async def get_score_history(
    session: AsyncSession,
    dataset_version_id: uuid.UUID,
    model: str,
    limit: int = 20,
) -> list[dict]:
    """Get score history for a given dataset version and model."""
    stmt = (
        select(EvalRun)
        .where(
            EvalRun.dataset_version_id == dataset_version_id,
            EvalRun.model == model,
            EvalRun.status == "completed",
        )
        .order_by(EvalRun.completed_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    runs = result.scalars().all()

    history = []
    for run in reversed(list(runs)):
        entry = {
            "run_id": str(run.id),
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "scores": run.aggregate_scores or {},
        }
        history.append(entry)

    return history
