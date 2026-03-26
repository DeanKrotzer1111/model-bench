"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { evals, datasets as dsApi } from "@/lib/api";
import type { EvalRun, Dataset } from "@/lib/types";
import { MetricsCard } from "@/components/MetricsCard";
import { ScoreBarChart } from "@/components/ScoreChart";
import clsx from "clsx";

export default function DashboardPage() {
  const [runs, setRuns] = useState<EvalRun[]>([]);
  const [allDatasets, setAllDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([evals.list({ limit: 20 }), dsApi.list()])
      .then(([r, d]) => {
        setRuns(r);
        setAllDatasets(d);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const completedRuns = runs.filter((r) => r.status === "completed");
  const latestScores = completedRuns[0]?.aggregate_scores ?? {};
  const scorerNames = Object.keys(latestScores).filter((k) => !k.startsWith("_"));

  // Chart data: latest runs with scores
  const chartData = completedRuns
    .slice(0, 10)
    .reverse()
    .map((run) => {
      const entry: Record<string, string | number> = {
        name: run.id.slice(0, 8),
      };
      if (run.aggregate_scores) {
        for (const [k, v] of Object.entries(run.aggregate_scores)) {
          if (!k.startsWith("_")) {
            entry[k] = (v as any).mean ?? 0;
          }
        }
      }
      return entry;
    });

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Overview of your evaluation runs and datasets.
        </p>
      </div>

      {/* Metrics cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricsCard
          title="Total Datasets"
          value={allDatasets.length}
          subtitle="Across all versions"
        />
        <MetricsCard
          title="Eval Runs"
          value={runs.length}
          subtitle={`${completedRuns.length} completed`}
        />
        <MetricsCard
          title="Latest Model"
          value={completedRuns[0]?.model ?? "-"}
          subtitle={
            completedRuns[0]?.completed_at
              ? new Date(completedRuns[0].completed_at).toLocaleDateString()
              : undefined
          }
        />
        <MetricsCard
          title="Avg Latency"
          value={
            latestScores._latency
              ? `${(latestScores._latency as any).mean_ms}ms`
              : "-"
          }
          subtitle="Latest run"
        />
      </div>

      {/* Score chart */}
      {chartData.length > 0 && scorerNames.length > 0 && (
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">
            Score Trend (Recent Runs)
          </h2>
          <ScoreBarChart data={chartData} scorerNames={scorerNames} />
        </div>
      )}

      {/* Recent runs table */}
      <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
        <div className="border-b border-gray-200 px-6 py-4">
          <h2 className="text-lg font-semibold text-gray-900">Recent Runs</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Run ID
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Model
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Scores
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Created
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 bg-white">
              {runs.map((run) => (
                <tr key={run.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 text-sm">
                    <Link
                      href={`/evals/${run.id}`}
                      className="font-mono text-brand-600 hover:text-brand-700"
                    >
                      {run.id.slice(0, 8)}...
                    </Link>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-900">
                    {run.model}
                  </td>
                  <td className="px-6 py-4 text-sm">
                    <span
                      className={clsx(
                        "inline-flex rounded-full px-2 py-0.5 text-xs font-medium",
                        run.status === "completed" &&
                          "bg-green-100 text-green-700",
                        run.status === "running" &&
                          "bg-blue-100 text-blue-700",
                        run.status === "failed" && "bg-red-100 text-red-700",
                        run.status === "pending" &&
                          "bg-gray-100 text-gray-600"
                      )}
                    >
                      {run.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-600">
                    {run.aggregate_scores
                      ? Object.entries(run.aggregate_scores)
                          .filter(([k]) => !k.startsWith("_"))
                          .map(
                            ([k, v]) =>
                              `${k}: ${((v as any).mean ?? 0).toFixed(2)}`
                          )
                          .join(", ")
                      : "-"}
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    {new Date(run.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
              {runs.length === 0 && (
                <tr>
                  <td
                    colSpan={5}
                    className="px-6 py-8 text-center text-sm text-gray-500"
                  >
                    No eval runs yet.{" "}
                    <Link
                      href="/evals"
                      className="text-brand-600 hover:text-brand-700"
                    >
                      Start one
                    </Link>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
