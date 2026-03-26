"use client";

import type { ComparisonRow, EvalRun } from "@/lib/types";
import clsx from "clsx";

interface ComparisonTableProps {
  rows: ComparisonRow[];
  runs: EvalRun[];
}

export function ComparisonTable({ rows, runs }: ComparisonTableProps) {
  if (rows.length === 0) {
    return (
      <p className="py-8 text-center text-gray-500">
        No comparison data available.
      </p>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Input
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Expected
            </th>
            {runs.map((run) => (
              <th
                key={run.id}
                className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500"
              >
                <div>{run.model}</div>
                <div className="font-normal normal-case text-gray-400">
                  {run.id.slice(0, 8)}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200 bg-white">
          {rows.map((row, idx) => (
            <tr key={idx} className="hover:bg-gray-50">
              <td className="max-w-xs truncate px-4 py-3 text-sm text-gray-900">
                {row.input}
              </td>
              <td className="max-w-xs truncate px-4 py-3 text-sm text-gray-600">
                {row.expected_output ?? "-"}
              </td>
              {runs.map((run) => {
                const output = row.outputs[run.id];
                const scoreMap = row.scores[run.id] ?? {};
                const avgScore = Object.values(scoreMap).length
                  ? Object.values(scoreMap).reduce(
                      (sum, s) => sum + (s as any).score,
                      0
                    ) / Object.values(scoreMap).length
                  : null;

                return (
                  <td key={run.id} className="px-4 py-3 text-sm">
                    <div className="max-w-xs truncate text-gray-900">
                      {output ?? <span className="text-red-500">Error</span>}
                    </div>
                    {avgScore !== null && (
                      <div
                        className={clsx(
                          "mt-1 inline-flex rounded-full px-2 py-0.5 text-xs font-medium",
                          avgScore >= 0.8
                            ? "bg-green-100 text-green-700"
                            : avgScore >= 0.5
                              ? "bg-yellow-100 text-yellow-700"
                              : "bg-red-100 text-red-700"
                        )}
                      >
                        {avgScore.toFixed(2)}
                      </div>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
