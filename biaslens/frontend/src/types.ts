export type Outcome = "bias_detected" | "no_clear_bias" | "insufficient_context";

export interface EvidenceSpan {
  field: "scenario" | "reasoning";
  quote: string;
  start: number;
  end: number;
  influence: number;
}

export interface InfluentialTerm {
  term: string;
  weight: number;
}

export interface Explanation {
  summary: string;
  why: string;
  impact: string;
  alternative_interpretation: string;
  recommendation: string;
  limitations: string;
  generated_by: "template" | "llm" | "rule";
  ai_generated: boolean;
  sources: string[];
}

export interface Prediction {
  label: string;
  name: string;
  raw_score: number | null;
  probability: number | null;
  confidence: number | null;
  calibrated: boolean;
  threshold: number;
  selected: boolean;
  evidence: EvidenceSpan[];
  evidence_uncertain: boolean;
  influential_terms: InfluentialTerm[];
  explanation: Explanation;
}

export interface AnalysisResponse {
  id: string;
  created_at: string;
  outcome: Outcome;
  labels: string[];
  predictions: Prediction[];
  scores: Record<string, number>;
  warnings: string[];
  demonstration_mode: boolean;
  model_version: string;
  model_type: string;
  calibrated: boolean;
  threshold: number;
  llm_used: boolean;
  input_summary: Record<string, number>;
  disclaimer: string;
}

export interface AnalysisSummary {
  id: string;
  created_at: string;
  outcome: Outcome;
  labels: string[];
  scenario_preview: string;
  demonstration_mode: boolean;
  model_version: string;
  llm_used: boolean;
}

export interface PaginatedAnalyses {
  items: AnalysisSummary[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface StoredAnalysis {
  id: string;
  created_at: string;
  outcome: Outcome;
  labels: string[];
  scenario: string;
  reasoning: string;
  alternatives: string | null;
  criteria: string | null;
  predictions: Prediction[];
  scores: Record<string, number>;
  warnings: string[];
  demonstration_mode: boolean;
  model_version: string;
  llm_used: boolean;
  disclaimer: string;
}

export interface BiasInfo {
  label: string;
  name: string;
  definition: string;
  typical_pattern: string;
  example: string;
  counterexamples: string[];
  corrective_questions: string[];
  review_techniques: string[];
  potential_impact: string;
  recommendation: string;
  sources: string[];
  source_note: string | null;
}

export interface BiasListResponse {
  biases: BiasInfo[];
  note: string;
}

export interface ModelStatus {
  available: boolean;
  model_type: string;
  version: string;
  demonstration_mode: boolean;
  trained_at: string | null;
  labels: string[];
  calibration: string | null;
  datasets: string[];
  n_train: number | null;
  threshold: number;
  evaluation_available: boolean;
  message: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  model_available: boolean;
  model_demo_mode: boolean;
  database: string;
}

export interface MetricSet {
  precision: number;
  recall: number;
  f1: number;
}

export interface ConfusionCounts {
  tp: number;
  fp: number;
  fn: number;
  tn: number;
}

export interface PerClassMetric {
  label: string;
  name: string;
  precision: number;
  recall: number;
  f1: number;
  support: number;
  predicted: number;
  confusion: ConfusionCounts;
}

export interface EvidenceEvaluation {
  evaluated: boolean;
  hit_rate: number | null;
  examples_checked: number;
  note: string;
}

export interface EvaluationResponse {
  available: boolean;
  notice: string | null;
  model_version: string | null;
  evaluated_at: string | null;
  dataset: string | null;
  split: string | null;
  synthetic: boolean | null;
  n_examples: number | null;
  labels: string[];
  threshold: number | null;
  thresholds: Record<string, number>;
  macro: MetricSet | null;
  micro: MetricSet | null;
  per_class: PerClassMetric[];
  evidence: EvidenceEvaluation | null;
  warnings: string[];
}

export interface DatasetIssue {
  row: number | null;
  field: string | null;
  message: string;
  severity: "error" | "warning";
}

export interface DatasetPreview {
  text: string;
  labels: string[];
  split: string | null;
}

export interface DatasetValidationResponse {
  valid: boolean;
  filename: string | null;
  rows: number;
  columns: string[];
  label_counts: Record<string, number>;
  split_counts: Record<string, number>;
  duplicate_count: number;
  errors: DatasetIssue[];
  warnings: DatasetIssue[];
  preview: DatasetPreview[];
  upload_token: string | null;
  message: string;
}

export interface TrainResponse {
  status: "trained" | "rejected" | "disabled";
  model_version: string | null;
  demo_mode: boolean;
  n_train: number;
  n_validation: number;
  labels: string[];
  calibration: string | null;
  trained_at: string | null;
  warnings: string[];
  message: string;
}
