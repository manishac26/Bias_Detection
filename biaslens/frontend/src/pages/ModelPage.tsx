import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BrainCircuit,
  Database,
  FileUp,
  FlaskConical,
  Info,
  Microscope,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  TriangleAlert,
  UploadCloud,
} from "lucide-react";
import { api, errorMessage } from "../api";
import type {
  DatasetValidationResponse,
  EvaluationResponse,
  MetricSet,
  ModelStatus,
  TrainResponse,
} from "../types";
import {
  cn,
  formatDate,
  formatNumber,
  formatPercent,
  titleCase,
} from "../lib/format";
import { themeFor } from "../lib/theme";
import {
  Alert,
  Badge,
  SectionHeading,
  Spinner,
} from "../components/ui";

function MetricCard({
  title,
  metric,
  hint,
}: {
  title: string;
  metric: MetricSet;
  hint: string;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
        {title}
      </p>
      <p className="mt-1 text-3xl font-semibold tabular-nums text-slate-900">
        {formatPercent(metric.f1)}
      </p>
      <p className="text-xs font-medium text-slate-500">F1 score</p>
      <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-100 pt-2 text-xs">
        <span className="text-slate-500">
          Precision{" "}
          <span className="font-semibold text-slate-700">
            {formatPercent(metric.precision)}
          </span>
        </span>
        <span className="text-slate-500">
          Recall{" "}
          <span className="font-semibold text-slate-700">
            {formatPercent(metric.recall)}
          </span>
        </span>
      </div>
      <p className="mt-2 text-[11px] leading-5 text-slate-400">{hint}</p>
    </div>
  );
}

function statusTone(available: boolean, demo: boolean): string {
  if (!available) return "border-rose-200 bg-rose-50";
  if (demo) return "border-amber-200 bg-amber-50/70";
  return "border-emerald-200 bg-emerald-50/60";
}

export default function ModelPage() {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [training, setTraining] = useState(false);
  const [trainError, setTrainError] = useState<string | null>(null);
  const [trainResult, setTrainResult] = useState<TrainResponse | null>(null);

  const [datasetFile, setDatasetFile] = useState<File | null>(null);
  const [datasetBusy, setDatasetBusy] = useState(false);
  const [datasetError, setDatasetError] = useState<string | null>(null);
  const [datasetResult, setDatasetResult] =
    useState<DatasetValidationResponse | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [statusPayload, evaluationPayload] = await Promise.all([
        api.getModelStatus(),
        api.getEvaluation(),
      ]);
      setStatus(statusPayload);
      setEvaluation(evaluationPayload);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const trainDevelopment = async () => {
    if (
      !window.confirm(
        "Retrain on the synthetic development dataset? This replaces the current model file and makes existing evaluation results stale.",
      )
    ) {
      return;
    }
    setTraining(true);
    setTrainError(null);
    setTrainResult(null);
    try {
      const response = await api.trainModel("development");
      setTrainResult(response);
      await load();
    } catch (caught) {
      setTrainError(errorMessage(caught));
    } finally {
      setTraining(false);
    }
  };

  const validateFile = async (file: File) => {
    setDatasetFile(file);
    setDatasetBusy(true);
    setDatasetError(null);
    setDatasetResult(null);
    try {
      const response = await api.validateDataset(file);
      setDatasetResult(response);
    } catch (caught) {
      setDatasetError(errorMessage(caught));
    } finally {
      setDatasetBusy(false);
    }
  };

  const trainUpload = async () => {
    if (!datasetResult?.upload_token) return;
    if (
      !window.confirm(
        "Train on this uploaded dataset? This replaces the current model file. Evaluation results will become stale until you run the evaluation script.",
      )
    ) {
      return;
    }
    setTraining(true);
    setTrainError(null);
    setTrainResult(null);
    try {
      const response = await api.trainModel("upload", datasetResult.upload_token);
      setTrainResult(response);
      await load();
    } catch (caught) {
      setTrainError(errorMessage(caught));
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Model transparency"
        title="Model & evaluation"
        description="Inspect the classifier, its calibration, the held-out metrics, and the exact data used for the demonstration. Metrics are shown only when they were produced by a real evaluation run."
        actions={
          <button
            type="button"
            className="btn-secondary"
            onClick={() => void load()}
            disabled={loading}
          >
            <RefreshCw className={cn("h-4 w-4", loading && "animate-spin")} />
            Refresh
          </button>
        }
      />

      {error ? (
        <Alert tone="error" title="Could not load model information">
          {error}
        </Alert>
      ) : null}

      {loading && !status ? (
        <div className="card flex items-center gap-2 px-5 py-12 text-sm text-slate-500">
          <Spinner />
          Loading model status…
        </div>
      ) : status ? (
        <>
          <section
            className={cn(
              "card overflow-hidden border",
              statusTone(status.available, status.demonstration_mode),
            )}
          >
            <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-start sm:justify-between sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-white/80 text-slate-700 ring-1 ring-inset ring-slate-200">
                  <BrainCircuit className="h-5 w-5" />
                </span>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-semibold text-slate-900">
                      {status.available ? "Classifier loaded" : "Classifier unavailable"}
                    </h2>
                    {status.demonstration_mode && status.available ? (
                      <Badge className="bg-amber-100 text-amber-800 ring-amber-200">
                        Demonstration mode
                      </Badge>
                    ) : null}
                  </div>
                  <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
                    {status.message}
                  </p>
                  <p className="mt-2 break-all font-mono text-[10px] text-slate-400">
                    {status.version}
                  </p>
                </div>
              </div>
              <Badge
                className={
                  status.available
                    ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
                    : "bg-rose-50 text-rose-700 ring-rose-200"
                }
              >
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    status.available ? "bg-emerald-500" : "bg-rose-500",
                  )}
                />
                {status.available ? "Available" : "Offline"}
              </Badge>
            </div>

            <div className="grid gap-4 border-t border-slate-200/70 bg-white/60 p-5 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Architecture
                </p>
                <p className="mt-1 text-sm font-medium leading-5 text-slate-800">
                  {status.model_type}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Calibration
                </p>
                <p className="mt-1 text-sm font-medium leading-5 text-slate-800">
                  {status.calibration ?? "Not available"}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Training records
                </p>
                <p className="mt-1 text-sm font-medium text-slate-800">
                  {formatNumber(status.n_train)}
                </p>
                <p className="text-[11px] text-slate-400">
                  Threshold {status.threshold.toFixed(2)}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Trained
                </p>
                <p className="mt-1 text-sm font-medium text-slate-800">
                  {formatDate(status.trained_at)}
                </p>
              </div>
            </div>

            <div className="border-t border-slate-200/70 bg-white/60 px-5 py-4 sm:px-6">
              <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                Supported labels
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {status.labels.map((label) => {
                  const theme = themeFor(label);
                  return (
                    <span
                      key={label}
                      className={cn(
                        "rounded-full px-2.5 py-1 text-[11px] font-semibold ring-1 ring-inset",
                        theme.badge,
                      )}
                    >
                      {titleCase(label)}
                    </span>
                  );
                })}
              </div>
              <p className="mt-3 text-[11px] leading-5 text-slate-500">
                Training sources: {status.datasets.join(", ") || "unknown"}.
                Insufficient-context is a deterministic rule, not a model label.
              </p>
            </div>
          </section>

          <section className="space-y-4">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-teal-700">
                  Held-out evaluation
                </p>
                <h2 className="mt-1 text-xl font-semibold text-slate-900">
                  Real metrics, with their limits
                </h2>
              </div>
              {evaluation?.available ? (
                <Badge className="bg-slate-100 text-slate-600 ring-slate-200">
                  n = {evaluation.n_examples} · split {evaluation.split}
                </Badge>
              ) : null}
            </div>

            {!evaluation?.available ? (
              <Alert tone="warning" title="No evaluation results available">
                {evaluation?.notice ??
                  "Run scripts/evaluate_model.py on a held-out split. This page never fabricates performance metrics."}
              </Alert>
            ) : (
              <>
                {evaluation.synthetic ? (
                  <Alert tone="warning" title="Synthetic evaluation data">
                    These metrics verify the pipeline on a small, hand-authored
                    synthetic dataset. They are not estimates of real-world
                    performance and must not be presented as such.
                  </Alert>
                ) : null}

                {evaluation.warnings.length ? (
                  <div className="card p-4">
                    <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                      Evaluation notes
                    </p>
                    <ul className="mt-2 space-y-1.5 text-xs leading-5 text-slate-600">
                      {evaluation.warnings.map((warning) => (
                        <li key={warning} className="flex gap-2">
                          <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-amber-500" />
                          {warning}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}

                <div className="grid gap-3 sm:grid-cols-2">
                  <MetricCard
                    title="Macro average"
                    metric={evaluation.macro ?? { precision: 0, recall: 0, f1: 0 }}
                    hint="Each label contributes equally, including weak labels."
                  />
                  <MetricCard
                    title="Micro average"
                    metric={evaluation.micro ?? { precision: 0, recall: 0, f1: 0 }}
                    hint="Every label-example decision contributes equally."
                  />
                </div>

                <div className="card overflow-hidden">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
                    <div>
                      <h3 className="text-sm font-semibold text-slate-900">
                        Per-label results
                      </h3>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Decision threshold{" "}
                        {evaluation.threshold !== null
                          ? formatPercent(evaluation.threshold)
                          : "—"}{" "}
                        · dataset {evaluation.dataset}
                      </p>
                    </div>
                    <Badge className="bg-slate-100 text-slate-600 ring-slate-200">
                      {formatDate(evaluation.evaluated_at)}
                    </Badge>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-xs">
                      <thead className="bg-slate-50 text-[10px] uppercase tracking-wide text-slate-500">
                        <tr>
                          <th className="px-4 py-2.5 font-bold">Label</th>
                          <th className="px-3 py-2.5 font-bold">Precision</th>
                          <th className="px-3 py-2.5 font-bold">Recall</th>
                          <th className="px-3 py-2.5 font-bold">F1</th>
                          <th className="px-3 py-2.5 font-bold">Support</th>
                          <th className="px-3 py-2.5 font-bold">Predicted</th>
                          <th className="px-3 py-2.5 font-bold">
                            TP / FP / FN / TN
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {evaluation.per_class.map((item) => {
                          const theme = themeFor(item.label);
                          return (
                            <tr key={item.label} className="hover:bg-slate-50/70">
                              <td className="whitespace-nowrap px-4 py-2.5">
                                <span className="flex items-center gap-2 font-medium text-slate-800">
                                  <span
                                    className={cn("h-2 w-2 rounded-full", theme.dot)}
                                  />
                                  {item.name}
                                </span>
                              </td>
                              <td className="px-3 py-2.5 tabular-nums text-slate-600">
                                {formatPercent(item.precision)}
                              </td>
                              <td className="px-3 py-2.5 tabular-nums text-slate-600">
                                {formatPercent(item.recall)}
                              </td>
                              <td className="px-3 py-2.5">
                                <div className="flex items-center gap-2">
                                  <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-100">
                                    <div
                                      className={cn("h-full rounded-full", theme.bar)}
                                      style={{ width: `${item.f1 * 100}%` }}
                                    />
                                  </div>
                                  <span className="tabular-nums font-semibold text-slate-700">
                                    {formatPercent(item.f1)}
                                  </span>
                                </div>
                              </td>
                              <td className="px-3 py-2.5 tabular-nums text-slate-600">
                                {item.support}
                              </td>
                              <td className="px-3 py-2.5 tabular-nums text-slate-600">
                                {item.predicted}
                              </td>
                              <td className="whitespace-nowrap px-3 py-2.5 font-mono text-[10px] text-slate-500">
                                {item.confusion.tp}/{item.confusion.fp}/
                                {item.confusion.fn}/{item.confusion.tn}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                {evaluation.evidence ? (
                  <div className="card p-5">
                    <div className="flex items-start gap-3">
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700 ring-1 ring-inset ring-teal-200">
                        <Microscope className="h-4 w-4" />
                      </span>
                      <div>
                        <h3 className="text-sm font-semibold text-slate-900">
                          Evidence localization check
                        </h3>
                        <p className="mt-1 text-sm leading-6 text-slate-600">
                          {evaluation.evidence.evaluated
                            ? `${formatPercent(evaluation.evidence.hit_rate)} overlap with gold spans across ${evaluation.evidence.examples_checked} checked prediction(s).`
                            : "No evidence-localization examples were available."}
                        </p>
                        <p className="mt-1 text-xs leading-5 text-slate-500">
                          {evaluation.evidence.note}
                        </p>
                      </div>
                    </div>
                  </div>
                ) : null}
              </>
            )}
          </section>

          <section className="grid gap-4 lg:grid-cols-2">
            <div className="card p-5">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-teal-700" />
                <h2 className="text-sm font-semibold text-slate-900">
                  How the classifier works
                </h2>
              </div>
              <ol className="mt-4 space-y-4">
                {[
                  {
                    title: "Text features",
                    text: "TF-IDF over word unigrams and bigrams from the reasoning text. Common English stop words are removed.",
                  },
                  {
                    title: "Multi-label classifier",
                    text: "One-vs-rest logistic regression learns a separate decision boundary for each supported bias category.",
                  },
                  {
                    title: "Probability calibration",
                    text: "Platt sigmoid calibration is fitted with cross-validation on the training split. If calibration fails, the app labels scores as uncalibrated.",
                  },
                  {
                    title: "Evidence localization",
                    text: "Positive TF-IDF × coefficient terms are mapped back to sentences. Influence is correlational, not causal proof.",
                  },
                ].map((item, index) => (
                  <li key={item.title} className="flex gap-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-100 text-[11px] font-bold text-slate-600">
                      {index + 1}
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-slate-800">
                        {item.title}
                      </p>
                      <p className="mt-0.5 text-xs leading-5 text-slate-500">
                        {item.text}
                      </p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            <div className="space-y-4">
              <div className="card p-5">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="h-4 w-4 text-amber-600" />
                  <h2 className="text-sm font-semibold text-slate-900">
                    What this model cannot do
                  </h2>
                </div>
                <ul className="mt-3 space-y-2 text-xs leading-5 text-slate-600">
                  {[
                    "It does not diagnose a person or measure a stable personality trait.",
                    "It does not infer protected characteristics or justify differential treatment.",
                    "It can miss context, irony, cultural framing, or evidence that was not written down.",
                    "A high score is a prompt for review, not proof that a decision is wrong.",
                    "Synthetic evaluation metrics are pipeline checks, not real-world accuracy estimates.",
                  ].map((item) => (
                    <li key={item} className="flex gap-2">
                      <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
              <Alert tone="info" title="Threshold selection">
                The global decision threshold is selected on the validation split.
                The test split is never used to choose thresholds, and every
                evaluation report states whether its data is synthetic.
              </Alert>
            </div>
          </section>

          <section className="card overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-4">
              <div className="flex items-center gap-2">
                <Database className="h-4 w-4 text-teal-700" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Dataset & training tools
                </h2>
              </div>
              <p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">
                Retraining replaces the active model file. Uploads are validated
                first, assigned deterministic splits, and stored locally only when
                valid.
              </p>
            </div>
            <div className="grid gap-5 p-5 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center gap-2">
                  <FlaskConical className="h-4 w-4 text-slate-500" />
                  <h3 className="text-sm font-semibold text-slate-800">
                    Synthetic demonstration data
                  </h3>
                </div>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  Rebuild the TF-IDF baseline from the labeled development JSONL.
                  This keeps demonstration mode on.
                </p>
                <button
                  type="button"
                  className="btn-secondary mt-3"
                  onClick={trainDevelopment}
                  disabled={training}
                >
                  {training ? <Spinner /> : <RefreshCw className="h-4 w-4" />}
                  Retrain demonstration model
                </button>
              </div>

              <div className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center gap-2">
                  <UploadCloud className="h-4 w-4 text-slate-500" />
                  <h3 className="text-sm font-semibold text-slate-800">
                    Validate an uploaded dataset
                  </h3>
                </div>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  CSV, JSONL, JSON, or Parquet. Required: text or
                  scenario/reasoning, plus a labels column. Maximum 5 MB.
                </p>
                <label className="btn-secondary mt-3 cursor-pointer">
                  <FileUp className="h-4 w-4" />
                  Choose file
                  <input
                    type="file"
                    className="sr-only"
                    accept=".csv,.jsonl,.ndjson,.json,.parquet"
                    onChange={(event) => {
                      const file = event.target.files?.[0];
                      if (file) void validateFile(file);
                      event.target.value = "";
                    }}
                  />
                </label>
                {datasetFile ? (
                  <p className="mt-2 truncate text-[11px] text-slate-500">
                    {datasetFile.name} · {(datasetFile.size / 1024).toFixed(1)} KB
                  </p>
                ) : null}
                {datasetBusy ? (
                  <p className="mt-2 flex items-center gap-2 text-xs text-slate-500">
                    <Spinner />
                    Validating…
                  </p>
                ) : null}
                {datasetError ? (
                  <p className="mt-2 text-xs text-rose-700">{datasetError}</p>
                ) : null}
                {datasetResult ? (
                  <div className="mt-3 space-y-2">
                    <Alert
                      tone={datasetResult.valid ? "success" : "error"}
                      title={datasetResult.valid ? "Dataset valid" : "Dataset rejected"}
                    >
                      {datasetResult.message}
                    </Alert>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge className="bg-slate-100 text-slate-600 ring-slate-200">
                        {datasetResult.rows} rows
                      </Badge>
                      {datasetResult.valid ? (
                        <Badge className="bg-teal-50 text-teal-700 ring-teal-200">
                          Token issued
                        </Badge>
                      ) : null}
                    </div>
                    {datasetResult.errors.slice(0, 3).map((issue) => (
                      <p key={issue.message} className="text-[11px] text-rose-700">
                        {issue.row ? `Row ${issue.row}: ` : ""}
                        {issue.message}
                      </p>
                    ))}
                    {datasetResult.preview.length ? (
                      <div className="rounded-lg border border-slate-200 bg-slate-50 p-2">
                        <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">
                          Preview
                        </p>
                        <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-slate-600">
                          {datasetResult.preview[0].text}
                        </p>
                      </div>
                    ) : null}
                    {datasetResult.valid && datasetResult.upload_token ? (
                      <button
                        type="button"
                        className="btn-primary w-full"
                        onClick={trainUpload}
                        disabled={training}
                      >
                        {training ? <Spinner /> : <BrainCircuit className="h-4 w-4" />}
                        Train on validated dataset
                      </button>
                    ) : null}
                  </div>
                ) : null}
              </div>
            </div>

            {trainResult ? (
              <div className="border-t border-slate-200 px-5 py-4">
                <Alert
                  tone={
                    trainResult.status === "trained"
                      ? "success"
                      : trainResult.status === "disabled"
                        ? "info"
                        : "warning"
                  }
                  title={
                    trainResult.status === "trained"
                      ? "Training complete"
                      : trainResult.status === "disabled"
                        ? "Training disabled"
                        : "Training rejected"
                  }
                >
                  <p>{trainResult.message}</p>
                  {trainResult.status === "trained" ? (
                    <p className="mt-1 text-xs">
                      Version {trainResult.model_version} ·{" "}
                      {trainResult.labels.length} labels ·{" "}
                      {trainResult.n_train} training records.
                      {trainResult.demo_mode
                        ? " Demonstration mode is ON."
                        : " Demonstration mode is OFF."}
                    </p>
                  ) : null}
                </Alert>
                {trainResult.status === "trained" ? (
                  <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-5 text-amber-700">
                    <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    Evaluation results are now stale. Re-run
                    scripts/evaluate_model.py to evaluate the new model version.
                  </p>
                ) : null}
              </div>
            ) : null}
            {trainError ? (
              <div className="border-t border-slate-200 px-5 py-4">
                <Alert tone="error" title="Training failed">
                  {trainError}
                </Alert>
              </div>
            ) : null}
          </section>

          <div className="flex items-start gap-2 text-[11px] leading-5 text-slate-400">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <p>
              Metrics are computed by <span className="font-mono">scripts/evaluate_model.py</span>{" "}
              on a held-out split and stored in{" "}
              <span className="font-mono">models/evaluation.json</span>. The API never
              invents numbers when that file is missing.
            </p>
          </div>
        </>
      ) : null}

      {status && !status.evaluation_available ? (
        <div className="flex items-start gap-2 text-[11px] leading-5 text-slate-400">
          <Activity className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <p>
            The evaluation file is missing. Run{" "}
            <span className="font-mono">python scripts/evaluate_model.py</span> from
            the project root to create it.
          </p>
        </div>
      ) : null}
    </div>
  );
}
