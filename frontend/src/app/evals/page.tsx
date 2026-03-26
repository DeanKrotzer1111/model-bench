"use client";

import { useState } from "react";
import Link from "next/link";
import { evals } from "@/lib/api";
import type { EvalConfig, EvalRun } from "@/lib/types";
import { EvalConfigForm } from "@/components/EvalConfig";
import clsx from "clsx";

export default function EvalsPage() {
  const [runs, setRuns] = useState<EvalRun[]>([]);
  const [loading, setLoading] = useState(false);
  const [runLoading, setRunLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);

  async function loadRuns() {
    setLoading(true);
    try {
      const data = await evals.list({ limit: 50 });
      setRuns(data);
      setLoaded(true);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleStartEval(config: EvalConfig) {
    setRunLoading(true);
    setError(null);
    try {
      const run = await evals.start(config);
      setRuns((prev) => [run, ...prev]);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setRunLoading(false);
    }
  }

  // Load runs on first render
  if (!loaded && !loading) {
    loadRuns();
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Evaluations</h1>
        <p className="mt-1 text-sm text-gray-500">
          Configure and run evaluations against your datasets.
        </p>
      </div>

      {/* Eval config form */}
      <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-lg font-semibold text-gray-900">
          New Evaluation
        </h2>
        <EvalConfigForm onSubmit={handleStartEval} loading={runLoading} />
        {error && (
          <p className="mt-4 text-sm text-red-600">{error}</p>
        )}
      </div>

      {/* Runs list */}
      <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-gray-200 px-6 py-4">
          <h2 className="text-lg font-semibold text-gray-900">
            Evaluation Runs
          </h2>
          <button
            onClick={loadRuns}
            disabled={loading}
            className="text-sm text-brand-600 hover:text-brand-700"
          >
            {loading ? "Loading..." : "Refresh"}
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  ID
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Model
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Scorers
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
                      {run.id.slice(0, 8)}
                    </Link>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-900">
                    {run.model}
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-600">
                    {run.scorer_names.join(", ")}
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
              {runs.length === 0 && !loading && (
                <tr>
                  <td
                    colSpan={6}
                    className="px-6 py-8 text-center text-sm text-gray-500"
                  >
                    No eval runs yet. Configure and start one above.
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
