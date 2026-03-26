"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { evals, results } from "@/lib/api";
import type { EvalRunDetail, RegressionAlert, ScoreHistoryEntry } from "@/lib/types";
import { MetricsCard } from "@/components/MetricsCard";
import { ScoreBarChart, ScoreLineChart } from "@/components/ScoreChart";
import clsx from "clsx";

export default function EvalRunPage() {
  const params = useParams();
  const runId = params.id as string;
  const [run, setRun] = useState<EvalRunDetail | null>(null);
  const [alerts, setAlerts] = useState<RegressionAlert[]>([]);
  const [history, setHistory] = useState<ScoreHistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!runId) return;
    Promise.all([
      evals.get(runId),
      results.regression(runId).catch(() => []),
      results.history(runId).catch(() => []),
    ])
      .then(([r, a, h]) => {
        setRun(r);
        setAlerts(a);
        setHistory(h);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [runId]);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand-600 border-t-transparent" />
      </div>
    );
  }

  if (!run) {
    return (
      <div className="py-12 text-center text-gray-500">Run not found.</div>
    );
  }

  const scorerNames = Object.keys(run.aggregate_scores ?? {}).filter(
    (k) => !k.startsWith("_")
  );
  const latencyInfo = (run.aggregate_scores as any)?._latency;

  // Bar chart: per-datapoint scores (first scorer)
  const perDatapointData = run.results.slice(0, 50).map((r, i) => {
    const entry: Record<string, string | number> = {
      name: `#${i + 1}`,
    };
    for (const [k, v] of Object.entries(r.scores)) {
      entry[k] = (v as any).score ?? 0;
    }
    return entry;
  });

  // History line chart
  const historyData = history.map((h) => {
    const entry: Record<string, string | number> = {
      label: h.run_id.slice(0, 8),
    };
    for (const [k, v] of Object.entries(h.scores)) {
      if (!k.startsWith("_")) {
        entry[k] = (v as any).mean ?? 0;
      }
    }
    return entry;
  });

  const regressions = alerts.filter((a) => a.regressed);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Link
              href="/evals"
              className="text-sm text-gray-500 hover:text-gray-700"
            >
              Evaluations
            </Link>
            <span className="text-gray-400">/</span>
            <span className="font-mono text-sm text-gray-900">
              {run.id.slice(0, 12)}
            </span>
          </div>
          <h1 className="mt-1 text-2xl font-bold text-gray-900">
            {run.model}
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            {run.scorer_names.join(", ")} | {run.results.length} datapoints
          </p>
        </div>
        <span
          className={clsx(
            "inline-flex rounded-full px-3 py-1 text-sm font-medium",
            run.status === "completed" && "bg-green-100 text-green-700",
            run.status === "running" && "bg-blue-100 text-blue-700",
            run.status === "failed" && "bg-red-100 text-red-700"
          )}
        >
          {run.status}
        </span>
      </div>

      {/* Regression alerts */}
      {regressions.length > 0 && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4">
          <h3 className="font-semibold text-red-800">Regression Detected</h3>
          <ul className="mt-2 space-y-1">
            {regressions.map((a) => (
              <li key={a.metric} className="text-sm text-red-700">
                <strong>{a.metric}</strong>: {a.previous_score.toFixed(4)} {"->"}
                {a.current_score.toFixed(4)} (delta: {a.delta.toFixed(4)})
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Metrics cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {scorerNames.map((name) => {
          const data = (run.aggregate_scores as any)?.[name];
          return (
            <MetricsCard
              key={name}
              title={name}
              value={data?.mean?.toFixed(4) ?? "-"}
              subtitle={`${data?.count ?? 0} samples`}
            />
          );
        })}
        {latencyInfo && (
          <MetricsCard
            title="Avg Latency"
            value={`${latencyInfo.mean_ms}ms`}
            subtitle={`p50: ${latencyInfo.p50_ms}ms, max: ${latencyInfo.max_ms}ms`}
          />
        )}
      </div>

      {/* Per-datapoint scores chart */}
      {perDatapointData.length > 0 && scorerNames.length > 0 && (
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">
            Per-Datapoint Scores
          </h2>
          <ScoreBarChart data={perDatapointData} scorerNames={scorerNames} />
        </div>
      )}

      {/* History chart */}
      {historyData.length > 1 && (
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Score History</h2>
          <ScoreLineChart data={historyData} lines={scorerNames} />
        </div>
      )}

      {/* Results table */}
      <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
        <div className="border-b border-gray-200 px-6 py-4">
          <h2 className="text-lg font-semibold text-gray-900">
            Detailed Results
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  #
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Input
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Expected
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Output
                </th>
                {scorerNames.map((name) => (
                  <th
                    key={name}
                    className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500"
                  >
                    {name}
                  </th>
                ))}
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Latency
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 bg-white">
              {run.results.map((r, i) => (
                <tr key={r.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm text-gray-400">{i + 1}</td>
                  <td className="max-w-xs truncate px-4 py-3 text-sm text-gray-900">
                    {r.input}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-sm text-gray-600">
                    {r.expected_output ?? "-"}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-sm text-gray-900">
                    {r.error ? (
                      <span className="text-red-500">{r.error}</span>
                    ) : (
                      r.actual_output ?? "-"
                    )}
                  </td>
                  {scorerNames.map((name) => {
                    const s = r.scores[name];
                    const score = s?.score;
                    return (
                      <td key={name} className="px-4 py-3 text-sm">
                        {score != null ? (
                          <span
                            className={clsx(
                              "inline-flex rounded-full px-2 py-0.5 text-xs font-medium",
                              score >= 0.8 && "bg-green-100 text-green-700",
                              score >= 0.5 &&
                                score < 0.8 &&
                                "bg-yellow-100 text-yellow-700",
                              score < 0.5 && "bg-red-100 text-red-700"
                            )}
                            title={s?.explanation}
                          >
                            {score.toFixed(2)}
                          </span>
                        ) : (
                          "-"
                        )}
                      </td>
                    );
                  })}
                  <td className="px-4 py-3 text-sm text-gray-500">
                    {r.latency_ms ? `${r.latency_ms.toFixed(0)}ms` : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
