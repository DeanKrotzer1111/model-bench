"use client";

import { useState, useEffect } from "react";
import { evals, datasets as dsApi } from "@/lib/api";
import type { Dataset, EvalConfig } from "@/lib/types";

interface EvalConfigFormProps {
  onSubmit: (config: EvalConfig) => void;
  loading?: boolean;
}

export function EvalConfigForm({ onSubmit, loading }: EvalConfigFormProps) {
  const [allDatasets, setAllDatasets] = useState<Dataset[]>([]);
  const [scorers, setScorers] = useState<string[]>([]);
  const [datasetId, setDatasetId] = useState("");
  const [model, setModel] = useState("claude-sonnet-4-20250514");
  const [provider, setProvider] = useState("claude");
  const [promptTemplate, setPromptTemplate] = useState("{{input}}");
  const [selectedScorers, setSelectedScorers] = useState<string[]>([
    "exact_match",
  ]);
  const [concurrency, setConcurrency] = useState(10);

  useEffect(() => {
    dsApi.list().then(setAllDatasets).catch(console.error);
    evals.listScorers().then(setScorers).catch(console.error);
  }, []);

  function toggleScorer(name: string) {
    setSelectedScorers((prev) =>
      prev.includes(name)
        ? prev.filter((s) => s !== name)
        : [...prev, name]
    );
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!datasetId || selectedScorers.length === 0) return;
    onSubmit({
      dataset_id: datasetId,
      model,
      provider,
      prompt_template: promptTemplate,
      scorer_names: selectedScorers,
      concurrency,
      scorer_config: {},
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Dataset */}
      <div>
        <label className="block text-sm font-medium text-gray-700">
          Dataset
        </label>
        <select
          value={datasetId}
          onChange={(e) => setDatasetId(e.target.value)}
          className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
          required
        >
          <option value="">Select a dataset...</option>
          {allDatasets.map((ds) => (
            <option key={ds.id} value={ds.id}>
              {ds.name} ({ds.version_count} versions)
            </option>
          ))}
        </select>
      </div>

      {/* Provider + Model */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">
            Provider
          </label>
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
          >
            <option value="claude">Claude (Anthropic)</option>
            <option value="openai">OpenAI</option>
            <option value="ollama">Ollama (Local)</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">
            Model
          </label>
          <input
            type="text"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
            placeholder="claude-sonnet-4-20250514"
          />
        </div>
      </div>

      {/* Prompt Template */}
      <div>
        <label className="block text-sm font-medium text-gray-700">
          Prompt Template
        </label>
        <textarea
          value={promptTemplate}
          onChange={(e) => setPromptTemplate(e.target.value)}
          rows={4}
          className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 font-mono text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
          placeholder="Use {{input}} as the placeholder for each datapoint's input."
        />
        <p className="mt-1 text-xs text-gray-400">
          Use {"{{input}}"} as the placeholder for datapoint input.
        </p>
      </div>

      {/* Scorers */}
      <div>
        <label className="block text-sm font-medium text-gray-700">
          Scorers
        </label>
        <div className="mt-2 flex flex-wrap gap-2">
          {scorers.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => toggleScorer(s)}
              className={`rounded-full border px-3 py-1 text-sm font-medium transition-colors ${
                selectedScorers.includes(s)
                  ? "border-brand-600 bg-brand-50 text-brand-700"
                  : "border-gray-300 bg-white text-gray-600 hover:bg-gray-50"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Concurrency */}
      <div>
        <label className="block text-sm font-medium text-gray-700">
          Concurrency
        </label>
        <input
          type="number"
          min={1}
          max={100}
          value={concurrency}
          onChange={(e) => setConcurrency(Number(e.target.value))}
          className="mt-1 block w-24 rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
        />
      </div>

      <button
        type="submit"
        disabled={loading || !datasetId || selectedScorers.length === 0}
        className="inline-flex items-center rounded-lg bg-brand-600 px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-brand-700 disabled:opacity-50"
      >
        {loading ? "Running Evaluation..." : "Start Evaluation"}
      </button>
    </form>
  );
}
