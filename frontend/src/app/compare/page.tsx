"use client";

import { useEffect, useState } from "react";
import { evals, results as resultsApi } from "@/lib/api";
import type { ComparisonOut, EvalRun } from "@/lib/types";
import { ComparisonTable } from "@/components/ComparisonTable";
import { ScoreBarChart } from "@/components/ScoreChart";

export default function ComparePage() {
  const [runs, setRuns] = useState<EvalRun[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<ComparisonOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    evals.list({ limit: 50 }).then(setRuns).catch(console.error);
  }, []);

  function toggleRun(id: string) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  async function handleCompare() {
    if (selectedIds.length < 2) {
      setError("Select at least 2 runs to compare.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await resultsApi.compare(selectedIds);
      setComparison(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Build aggregate chart data
  const aggregateChart = comparison
    ? comparison.runs.map((run) => {
        const agg = comparison.aggregate[run.id] ?? {};
        const entry: Record<string, string | number> = {
          name: `${run.model} (${run.id.slice(0, 6)})`,
        };
        for (const [k, v] of Object.entries(agg)) {
          if (!k.startsWith("_")) {
            entry[k] = (v as any).mean ?? 0;
          }
        }
        return entry;
      })
    : [];

  const scorerNames = comparison
    ? [
        ...new Set(
          comparison.runs.flatMap((r) =>
            Object.keys(comparison.aggregate[r.id] ?? {}).filter(
              (k) => !k.startsWith("_")
            )
          )
        ),
      ]
    : [];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Compare Runs</h1>
        <p className="mt-1 text-sm text-gray-500">
          Select eval runs to compare side-by-side.
        </p>
      </div>

      {/* Run selection */}
      <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-lg font-semibold text-gray-900">
          Select Runs
        </h2>
        <div className="max-h-64 space-y-2 overflow-y-auto">
          {runs
            .filter((r) => r.status === "completed")
            .map((run) => (
              <label
                key={run.id}
                className="flex cursor-pointer items-center gap-3 rounded-lg border border-gray-200 p-3 transition-colors hover:bg-gray-50"
              >
                <input
                  type="checkbox"
                  checked={selectedIds.includes(run.id)}
                  onChange={() => toggleRun(run.id)}
                  className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
                />
                <div className="flex-1">
                  <span className="text-sm font-medium text-gray-900">
                    {run.model}
                  </span>
                  <span className="ml-2 font-mono text-xs text-gray-400">
                    {run.id.slice(0, 8)}
                  </span>
                </div>
                <span className="text-xs text-gray-500">
                  {new Date(run.created_at).toLocaleDateString()}
                </span>
              </label>
            ))}
          {runs.filter((r) => r.status === "completed").length === 0 && (
            <p className="py-4 text-center text-sm text-gray-500">
              No completed runs available for comparison.
            </p>
          )}
        </div>

        <div className="mt-4 flex items-center gap-3">
          <button
            onClick={handleCompare}
            disabled={loading || selectedIds.length < 2}
            className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-700 disabled:opacity-50"
          >
            {loading ? "Comparing..." : "Compare Selected"}
          </button>
          <span className="text-sm text-gray-500">
            {selectedIds.length} selected
          </span>
        </div>

        {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
      </div>

      {/* Comparison results */}
      {comparison && (
        <>
          {/* Aggregate scores chart */}
          {aggregateChart.length > 0 && scorerNames.length > 0 && (
            <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold text-gray-900">
                Aggregate Score Comparison
              </h2>
              <ScoreBarChart
                data={aggregateChart}
                scorerNames={scorerNames}
              />
            </div>
          )}

          {/* Row-level comparison */}
          <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-lg font-semibold text-gray-900">
              Side-by-Side Outputs
            </h2>
            <ComparisonTable
              rows={comparison.rows}
              runs={comparison.runs}
            />
          </div>
        </>
      )}
    </div>
  );
}
