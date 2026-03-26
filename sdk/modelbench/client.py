"""Python SDK client for the ModelBench API."""
from __future__ import annotations

import json
from typing import Any, BinaryIO

import httpx


class ModelBenchClient:
    """Synchronous client for the ModelBench REST API."""

    def __init__(self, base_url: str = "http://localhost:8000", api_key: str | None = None):
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.Client(base_url=base_url, headers=headers, timeout=300.0)

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _get(self, path: str, **params) -> Any:
        resp = self._client.get(path, params=params)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, body: dict | list | None = None) -> Any:
        resp = self._client.post(path, json=body)
        resp.raise_for_status()
        if resp.status_code == 204:
            return None
        return resp.json()

    def _delete(self, path: str) -> None:
        resp = self._client.delete(path)
        resp.raise_for_status()

    # ------------------------------------------------------------------ #
    # Datasets
    # ------------------------------------------------------------------ #

    def list_datasets(self) -> list[dict]:
        return self._get("/api/datasets")

    def create_dataset(self, name: str, description: str | None = None) -> dict:
        return self._post("/api/datasets", {"name": name, "description": description})

    def get_dataset(self, dataset_id: str) -> dict:
        return self._get(f"/api/datasets/{dataset_id}")

    def delete_dataset(self, dataset_id: str) -> None:
        self._delete(f"/api/datasets/{dataset_id}")

    def create_version(self, dataset_id: str, description: str | None = None) -> dict:
        return self._post(
            f"/api/datasets/{dataset_id}/versions",
            {"description": description},
        )

    def add_datapoints(
        self,
        dataset_id: str,
        version: int,
        datapoints: list[dict],
    ) -> list[dict]:
        return self._post(
            f"/api/datasets/{dataset_id}/versions/{version}/datapoints",
            datapoints,
        )

    def upload_file(
        self,
        dataset_id: str,
        version: int,
        file_path: str,
    ) -> dict:
        """Upload a .csv or .jsonl file."""
        with open(file_path, "rb") as f:
            files = {"file": (file_path.split("/")[-1], f)}
            resp = self._client.post(
                f"/api/datasets/{dataset_id}/versions/{version}/upload",
                files=files,
                headers={},  # let httpx set content-type for multipart
            )
            resp.raise_for_status()
            return resp.json()

    # ------------------------------------------------------------------ #
    # Evaluations
    # ------------------------------------------------------------------ #

    def list_scorers(self) -> list[str]:
        return self._get("/api/evals/scorers")

    def start_eval(
        self,
        dataset_id: str,
        model: str = "claude-sonnet-4-20250514",
        prompt_template: str = "{{input}}",
        scorer_names: list[str] | None = None,
        provider: str = "claude",
        concurrency: int = 10,
        scorer_config: dict | None = None,
        dataset_version: int | None = None,
    ) -> dict:
        body = {
            "dataset_id": dataset_id,
            "model": model,
            "prompt_template": prompt_template,
            "scorer_names": scorer_names or ["exact_match"],
            "provider": provider,
            "concurrency": concurrency,
            "scorer_config": scorer_config or {},
        }
        if dataset_version is not None:
            body["dataset_version"] = dataset_version
        return self._post("/api/evals", body)

    def list_eval_runs(
        self,
        dataset_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if dataset_id:
            params["dataset_id"] = dataset_id
        return self._get("/api/evals", **params)

    def get_eval_run(self, run_id: str) -> dict:
        return self._get(f"/api/evals/{run_id}")

    # ------------------------------------------------------------------ #
    # Results
    # ------------------------------------------------------------------ #

    def compare_runs(self, run_ids: list[str]) -> dict:
        return self._post("/api/results/compare", {"run_ids": run_ids})

    def check_regression(self, run_id: str, threshold: float | None = None) -> list[dict]:
        params = {}
        if threshold is not None:
            params["threshold"] = threshold
        return self._get(f"/api/results/{run_id}/regression", **params)

    def get_score_history(self, run_id: str, limit: int = 20) -> list[dict]:
        return self._get(f"/api/results/{run_id}/history", limit=limit)
