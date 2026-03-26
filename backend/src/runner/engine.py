from __future__ import annotations

import asyncio
import logging
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from src.datasets.models import DataPoint, DatasetVersion, EvalResult, EvalRun
from src.datasets.schemas import EvalConfigIn
from src.datasets.service import (
    create_eval_run,
    get_latest_version,
    get_version,
    save_eval_results,
)
from src.runner.providers import ModelProvider, get_provider
from src.runner.schemas import DataPointResult, ScorerResult
from src.scorers.base import BaseScorer
from src.scorers.registry import get_scorer

logger = logging.getLogger(__name__)


class EvalEngine:
    """
    Orchestrates an evaluation run:
    1. Load datapoints from a dataset version.
    2. Run each datapoint through the model provider in parallel.
    3. Score each output with the configured scorers.
    4. Persist results and aggregate scores.
    """

    def __init__(
        self,
        session: AsyncSession,
        config: EvalConfigIn,
    ):
        self.session = session
        self.config = config
        self.provider: ModelProvider | None = None
        self.scorers: list[BaseScorer] = []

    # --------------------------------------------------------------------- #
    # Public API
    # --------------------------------------------------------------------- #

    async def run(self) -> EvalRun:
        """Execute the full eval pipeline and return the persisted EvalRun."""
        # 1. Resolve dataset version
        version = await self._resolve_version()
        if version is None:
            raise ValueError("Dataset or version not found")

        datapoints = version.datapoints
        if not datapoints:
            raise ValueError("Dataset version has no datapoints")

        # 2. Create the run record
        eval_run = await create_eval_run(
            self.session,
            dataset_version_id=version.id,
            model=self.config.model,
            prompt_template=self.config.prompt_template,
            scorer_names=self.config.scorer_names,
            config=self.config.scorer_config,
            status="running",
            started_at=datetime.now(timezone.utc),
        )

        # 3. Set up provider + scorers
        self.provider = get_provider(
            self.config.provider, model=self.config.model
        )
        self.scorers = [
            get_scorer(name, config=self.config.scorer_config)
            for name in self.config.scorer_names
        ]

        try:
            # 4. Run inference + scoring in parallel
            results = await self._run_datapoints(datapoints)

            # 5. Persist individual results
            eval_results = self._build_eval_results(eval_run.id, datapoints, results)
            await save_eval_results(self.session, eval_results)

            # 6. Compute aggregates
            aggregates = self._compute_aggregates(results)
            eval_run.aggregate_scores = aggregates
            eval_run.status = "completed"
            eval_run.completed_at = datetime.now(timezone.utc)

        except Exception as exc:
            logger.exception("Eval run %s failed", eval_run.id)
            eval_run.status = "failed"
            eval_run.error_message = str(exc)
            eval_run.completed_at = datetime.now(timezone.utc)

        finally:
            if self.provider:
                await self.provider.close()

        await self.session.flush()
        return eval_run

    # --------------------------------------------------------------------- #
    # Internals
    # --------------------------------------------------------------------- #

    async def _resolve_version(self) -> DatasetVersion | None:
        if self.config.dataset_version is not None:
            return await get_version(
                self.session, self.config.dataset_id, self.config.dataset_version
            )
        return await get_latest_version(self.session, self.config.dataset_id)

    async def _run_datapoints(
        self, datapoints: list[DataPoint]
    ) -> list[DataPointResult]:
        sem = asyncio.Semaphore(self.config.concurrency)

        async def _process(dp: DataPoint) -> DataPointResult:
            async with sem:
                return await self._process_single(dp)

        tasks = [_process(dp) for dp in datapoints]
        return await asyncio.gather(*tasks)

    async def _process_single(self, dp: DataPoint) -> DataPointResult:
        prompt = self.config.prompt_template.replace("{{input}}", dp.input)
        start = time.perf_counter()
        actual_output: str | None = None
        error: str | None = None

        try:
            assert self.provider is not None
            actual_output = await self.provider.generate(prompt)
        except Exception as exc:
            error = str(exc)

        latency_ms = (time.perf_counter() - start) * 1000

        # Score
        scores: dict[str, ScorerResult] = {}
        if actual_output is not None:
            for scorer in self.scorers:
                try:
                    sr = await scorer.score(
                        output=actual_output,
                        expected=dp.expected_output,
                        input_text=dp.input,
                    )
                    scores[scorer.name] = sr
                except Exception as exc:
                    scores[scorer.name] = ScorerResult(
                        score=0.0, explanation=f"Scorer error: {exc}"
                    )

        return DataPointResult(
            input=dp.input,
            expected_output=dp.expected_output,
            actual_output=actual_output,
            scores=scores,
            error=error,
            latency_ms=latency_ms,
        )

    @staticmethod
    def _build_eval_results(
        run_id: uuid.UUID,
        datapoints: list[DataPoint],
        results: list[DataPointResult],
    ) -> list[EvalResult]:
        eval_results: list[EvalResult] = []
        for dp, res in zip(datapoints, results):
            scores_json = {
                name: {"score": sr.score, "explanation": sr.explanation}
                for name, sr in res.scores.items()
            }
            eval_results.append(
                EvalResult(
                    eval_run_id=run_id,
                    datapoint_id=dp.id,
                    input=res.input,
                    expected_output=res.expected_output,
                    actual_output=res.actual_output,
                    scores=scores_json,
                    error=res.error,
                    latency_ms=res.latency_ms,
                )
            )
        return eval_results

    @staticmethod
    def _compute_aggregates(results: list[DataPointResult]) -> dict:
        """Compute mean score per scorer across all datapoints."""
        if not results:
            return {}

        scorer_sums: dict[str, float] = {}
        scorer_counts: dict[str, int] = {}

        for res in results:
            for name, sr in res.scores.items():
                scorer_sums[name] = scorer_sums.get(name, 0.0) + sr.score
                scorer_counts[name] = scorer_counts.get(name, 0) + 1

        aggregates: dict[str, dict] = {}
        for name in scorer_sums:
            count = scorer_counts[name]
            mean = scorer_sums[name] / count if count > 0 else 0.0
            aggregates[name] = {
                "mean": round(mean, 4),
                "count": count,
            }

        # Overall latency stats
        latencies = [r.latency_ms for r in results if r.latency_ms is not None]
        if latencies:
            aggregates["_latency"] = {
                "mean_ms": round(sum(latencies) / len(latencies), 1),
                "p50_ms": round(sorted(latencies)[len(latencies) // 2], 1),
                "max_ms": round(max(latencies), 1),
            }

        return aggregates
