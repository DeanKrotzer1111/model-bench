"""Decorator for wrapping Python functions as ModelBench evaluations."""
from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

from modelbench.client import ModelBenchClient


def eval_fn(
    dataset_id: str,
    scorer_names: list[str] | None = None,
    model: str = "claude-sonnet-4-20250514",
    provider: str = "claude",
    base_url: str = "http://localhost:8000",
    fail_on_regression: bool = False,
    regression_threshold: float = 0.05,
):
    """
    Decorator that wraps a function as a ModelBench eval.

    The decorated function should accept an input string and return an output
    string. The decorator will:
    1. Start an eval run via the API with the given config.
    2. Optionally check for regressions.
    3. Return the eval run result.

    Usage:
        @eval_fn(dataset_id="...", scorer_names=["exact_match", "bleu"])
        def my_eval(input_text: str) -> str:
            return call_my_model(input_text)

        result = my_eval()
    """

    def decorator(fn: Callable[[str], str]):
        @functools.wraps(fn)
        def wrapper(**kwargs) -> dict:
            # Build prompt template from the function
            prompt_template = kwargs.get("prompt_template", "{{input}}")
            concurrency = kwargs.get("concurrency", 10)

            client = ModelBenchClient(base_url=base_url)
            try:
                run = client.start_eval(
                    dataset_id=dataset_id,
                    model=model,
                    prompt_template=prompt_template,
                    scorer_names=scorer_names or ["exact_match"],
                    provider=provider,
                    concurrency=concurrency,
                )

                if fail_on_regression and run.get("status") == "completed":
                    alerts = client.check_regression(
                        run["id"], threshold=regression_threshold
                    )
                    regressions = [a for a in alerts if a.get("regressed")]
                    if regressions:
                        msg = "Regression detected:\n"
                        for a in regressions:
                            msg += (
                                f"  {a['metric']}: {a['previous_score']:.4f} -> "
                                f"{a['current_score']:.4f} (delta: {a['delta']:.4f})\n"
                            )
                        raise RegressionError(msg, alerts=regressions)

                return run
            finally:
                client.close()

        # Attach metadata
        wrapper._modelbench_eval = True
        wrapper._dataset_id = dataset_id
        wrapper._scorer_names = scorer_names
        return wrapper

    return decorator


class RegressionError(Exception):
    """Raised when a regression is detected during a CI eval."""

    def __init__(self, message: str, alerts: list[dict] | None = None):
        super().__init__(message)
        self.alerts = alerts or []
