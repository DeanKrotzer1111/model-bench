export interface Dataset {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  version_count: number;
}

export interface DatasetVersion {
  id: string;
  dataset_id: string;
  version: number;
  description: string | null;
  created_at: string;
  datapoint_count: number;
}

export interface DataPoint {
  id: string;
  version_id: string;
  input: string;
  expected_output: string | null;
  metadata: Record<string, unknown> | null;
  split: string | null;
}

export interface EvalConfig {
  dataset_id: string;
  dataset_version?: number;
  model: string;
  prompt_template: string;
  scorer_names: string[];
  concurrency: number;
  provider: string;
  scorer_config: Record<string, unknown>;
}

export interface EvalRun {
  id: string;
  dataset_version_id: string | null;
  model: string;
  prompt_template: string;
  scorer_names: string[];
  config: Record<string, unknown>;
  aggregate_scores: Record<string, { mean: number; count: number }> | null;
  status: "pending" | "running" | "completed" | "failed";
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface EvalResult {
  id: string;
  eval_run_id: string;
  datapoint_id: string | null;
  input: string;
  expected_output: string | null;
  actual_output: string | null;
  scores: Record<string, { score: number; explanation: string }>;
  error: string | null;
  latency_ms: number | null;
}

export interface EvalRunDetail extends EvalRun {
  results: EvalResult[];
}

export interface ComparisonRow {
  input: string;
  expected_output: string | null;
  outputs: Record<string, string | null>;
  scores: Record<string, Record<string, { score: number; explanation: string }>>;
}

export interface ComparisonOut {
  runs: EvalRun[];
  rows: ComparisonRow[];
  aggregate: Record<string, Record<string, { mean: number; count: number }>>;
}

export interface RegressionAlert {
  metric: string;
  previous_score: number;
  current_score: number;
  delta: number;
  threshold: number;
  regressed: boolean;
}

export interface ScoreHistoryEntry {
  run_id: string;
  completed_at: string | null;
  scores: Record<string, { mean: number; count: number }>;
}
