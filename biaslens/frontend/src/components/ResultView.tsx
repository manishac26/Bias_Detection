import {
  CalendarClock,
  Cpu,
  MessageSquareText,
  RotateCcw,
  ScanSearch,
  ShieldCheck,
} from "lucide-react";
import type { Prediction } from "../types";
import { formatDate } from "../lib/format";
import { outcomeFor } from "../lib/theme";
import HighlightedText from "./HighlightedText";
import PredictionCard from "./PredictionCard";
import { Alert, CopyButton, OutcomeBadge } from "./ui";

export interface ResultViewProps {
  outcome: string;
  scenario: string;
  reasoning: string;
  predictions: Prediction[];
  warnings: string[];
  demonstrationMode: boolean;
  modelVersion: string;
  modelType?: string;
  llmUsed?: boolean;
  disclaimer: string;
  createdAt?: string;
  onReset?: () => void;
}

export default function ResultView({
  outcome,
  scenario,
  reasoning,
  predictions,
  warnings,
  demonstrationMode,
  modelVersion,
  modelType = "TF-IDF + one-vs-rest logistic regression",
  llmUsed = false,
  disclaimer,
  createdAt,
  onReset,
}: ResultViewProps) {
  const theme = outcomeFor(outcome);
  const hasEvidence = predictions.some((prediction) => prediction.evidence.length > 0);
  const payload = {
    outcome,
    predictions,
    warnings,
    model_version: modelVersion,
    created_at: createdAt ?? null,
  };

  return (
    <section className="card overflow-hidden" aria-label="Analysis result">
      <div className="border-b border-slate-200 bg-white p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <OutcomeBadge outcome={outcome} />
            <h2 className="mt-3 text-xl font-semibold text-slate-900">
              {theme.label}
            </h2>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
              {theme.description}
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap gap-2">
            <CopyButton text={JSON.stringify(payload, null, 2)} />
            {onReset ? (
              <button type="button" className="btn-secondary" onClick={onReset}>
                <RotateCcw className="h-4 w-4" />
                New analysis
              </button>
            ) : null}
          </div>
        </div>

        <div className="mt-5 grid gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500 sm:grid-cols-3">
          <div className="flex items-start gap-2">
            <CalendarClock className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>
              <span className="block font-semibold text-slate-700">Analyzed</span>
              {formatDate(createdAt)}
            </span>
          </div>
          <div className="flex min-w-0 items-start gap-2">
            <Cpu className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span className="min-w-0">
              <span className="block font-semibold text-slate-700">Model</span>
              <span className="block truncate font-mono text-[10px]" title={modelVersion}>
                {modelVersion}
              </span>
            </span>
          </div>
          <div className="flex items-start gap-2">
            <MessageSquareText className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>
              <span className="block font-semibold text-slate-700">Explanations</span>
              {llmUsed ? "LLM-assisted, template-grounded" : "Deterministic templates"}
            </span>
          </div>
        </div>
      </div>

      <div className="space-y-5 p-5 sm:p-6">
        {demonstrationMode ? (
          <Alert tone="warning" title="Demonstration mode">
            This model was trained on a small synthetic development dataset. The
            predictions and metrics are illustrative, not validated for real-world
            use.
          </Alert>
        ) : null}

        {hasEvidence ? (
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="mb-3 flex items-center gap-2">
              <ScanSearch className="h-4 w-4 text-teal-700" />
              <h3 className="text-sm font-semibold text-slate-900">
                Where the pattern appears in your text
              </h3>
            </div>
            <HighlightedText
              scenario={scenario}
              reasoning={reasoning}
              predictions={predictions}
            />
          </div>
        ) : null}

        <div className="space-y-4">
          {predictions.map((prediction, index) => (
            <PredictionCard
              key={`${prediction.label}-${index}`}
              prediction={prediction}
              rank={index + 1}
            />
          ))}
        </div>

        {warnings.length ? (
          <details className="rounded-xl border border-slate-200 bg-white px-4 py-3">
            <summary className="cursor-pointer text-sm font-semibold text-slate-700">
              Notes from the analysis ({warnings.length})
            </summary>
            <ul className="mt-3 space-y-2 text-xs leading-5 text-slate-600">
              {warnings.map((warning) => (
                <li key={warning} className="flex gap-2">
                  <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                  <span>{warning}</span>
                </li>
              ))}
            </ul>
          </details>
        ) : null}

        <div className="flex gap-3 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs leading-5 text-slate-600">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
          <p>{disclaimer}</p>
        </div>

        <p className="text-[11px] leading-5 text-slate-400">
          {modelType}. Explanations are generated from the stored prediction and
          evidence, not from a separate psychological assessment.
        </p>
      </div>
    </section>
  );
}
