"""CI integration helpers for ModelBench.

Use in CI pipelines (GitHub Actions, GitLab CI, etc.) to automatically
run evals and fail the build on regressions.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any

from modelbench.client import ModelBenchClient
from modelbench.decorators import RegressionError


def ci_eval(
    dataset_id: str,
    model: str = "claude-sonnet-4-20250514",
    prompt_template: str = "{{input}}",
    scorer_names: list[str] | None = None,
    provider: str = "claude",
    concurrency: int = 10,
    regression_threshold: float = 0.05,
    base_url: str | None = None,
    fail_on_regression: bool = True,
) -> dict[str, Any]:
    """
    Run an eval and check for regressions. Designed for CI pipelines.

    Returns the eval run dict. Raises SystemExit(1) if regression detected
    and fail_on_regression is True.

    Environment variables:
        MODELBENCH_URL: Override base_url
        MODELBENCH_API_KEY: API key for auth
        MODELBENCH_THRESHOLD: Override regression_threshold
    """
    url = base_url or os.environ.get("MODELBENCH_URL", "http://localhost:8000")
    api_key = os.environ.get("MODELBENCH_API_KEY")
    threshold = float(
        os.environ.get("MODELBENCH_THRESHOLD", str(regression_threshold))
    )

    client = ModelBenchClient(base_url=url, api_key=api_key)

    try:
        print(f"[ModelBench CI] Starting eval: model={model}, dataset={dataset_id}")
        print(f"[ModelBench CI] Scorers: {scorer_names or ['exact_match']}")

        run = client.start_eval(
            dataset_id=dataset_id,
            model=model,
            prompt_template=prompt_template,
            scorer_names=scorer_names or ["exact_match"],
            provider=provider,
            concurrency=concurrency,
        )

        run_id = run["id"]
        status = run["status"]
        print(f"[ModelBench CI] Run {run_id} completed with status: {status}")

        if status == "failed":
            print(f"[ModelBench CI] Error: {run.get('error_message', 'unknown')}")
            if fail_on_regression:
                sys.exit(1)
            return run

        # Print scores
        agg = run.get("aggregate_scores") or {}
        for metric, data in agg.items():
            if not metric.startswith("_"):
                mean = data.get("mean", 0)
                print(f"[ModelBench CI]   {metric}: {mean:.4f}")

        # Check regression
        if fail_on_regression:
            alerts = client.check_regression(run_id, threshold=threshold)
            regressions = [a for a in alerts if a.get("regressed")]

            if regressions:
                print("[ModelBench CI] REGRESSION DETECTED:")
                for a in regressions:
                    print(
                        f"[ModelBench CI]   {a['metric']}: "
                        f"{a['previous_score']:.4f} -> {a['current_score']:.4f} "
                        f"(delta: {a['delta']:.4f}, threshold: {threshold})"
                    )
                sys.exit(1)
            else:
                print("[ModelBench CI] No regressions detected.")

        return run

    finally:
        client.close()


def main() -> None:
    """CLI entry point: python -m modelbench.ci --dataset-id ... --model ..."""
    import argparse

    parser = argparse.ArgumentParser(description="ModelBench CI Runner")
    parser.add_argument("--dataset-id", required=True, help="Dataset UUID")
    parser.add_argument("--model", default="claude-sonnet-4-20250514")
    parser.add_argument("--provider", default="claude")
    parser.add_argument("--prompt-template", default="{{input}}")
    parser.add_argument(
        "--scorers",
        nargs="+",
        default=["exact_match"],
        help="Scorer names",
    )
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--threshold", type=float, default=0.05)
    parser.add_argument("--base-url", default=None)
    parser.add_argument(
        "--no-fail",
        action="store_true",
        help="Don't fail on regression",
    )

    args = parser.parse_args()

    ci_eval(
        dataset_id=args.dataset_id,
        model=args.model,
        provider=args.provider,
        prompt_template=args.prompt_template,
        scorer_names=args.scorers,
        concurrency=args.concurrency,
        regression_threshold=args.threshold,
        base_url=args.base_url,
        fail_on_regression=not args.no_fail,
    )


if __name__ == "__main__":
    main()
