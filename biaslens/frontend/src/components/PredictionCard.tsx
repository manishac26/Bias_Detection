import {
  ArrowDownRight,
  Compass,
  Lightbulb,
  ListChecks,
  Quote,
  ShieldAlert,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import type { Prediction } from "../types";
import { confidenceOf, formatPercent, cn } from "../lib/format";
import { themeFor } from "../lib/theme";
import { Badge, ProbabilityBar } from "./ui";

function ExplanationBlock({
  icon,
  title,
  children,
  tone = "default",
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
  tone?: "default" | "warning";
}) {
  return (
    <div
      className={cn(
        "rounded-xl border p-3.5",
        tone === "warning"
          ? "border-amber-200 bg-amber-50/70"
          : "border-slate-200 bg-slate-50/60",
      )}
    >
      <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
        {icon}
        {title}
      </div>
      <p className="mt-2 text-sm leading-6 text-slate-700">{children}</p>
    </div>
  );
}

export default function PredictionCard({
  prediction,
  rank,
}: {
  prediction: Prediction;
  rank: number;
}) {
  const theme = themeFor(prediction.label);
  const Icon = theme.icon;
  const confidence = confidenceOf(prediction);
  const explanation = prediction.explanation;

  return (
    <article className="card overflow-hidden">
      <div className={cn("border-b px-4 py-4 sm:px-5", theme.border, theme.soft)}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex min-w-0 items-start gap-3">
            <span
              className={cn(
                "mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/80 ring-1 ring-inset",
                theme.badge,
              )}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-base font-semibold text-slate-900">
                  {prediction.name}
                </h3>
                <Badge className={theme.badge}>#{rank}</Badge>
                {prediction.selected ? (
                  <Badge className="bg-white/80 text-slate-700 ring-slate-200">
                    Above threshold
                  </Badge>
                ) : null}
              </div>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                {prediction.label}
              </p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-2xl font-semibold tabular-nums text-slate-900">
              {formatPercent(confidence.value)}
            </p>
            <p className="text-[11px] font-medium text-slate-500">
              {confidence.label}
            </p>
          </div>
        </div>

        <div className="mt-4">
          {confidence.value !== null ? (
            <>
              <ProbabilityBar
                value={confidence.value}
                threshold={prediction.threshold}
                colorClass={theme.bar}
                label={`${prediction.name}: ${formatPercent(confidence.value)} against a threshold of ${formatPercent(prediction.threshold)}`}
              />
              <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                <span>
                  Threshold {formatPercent(prediction.threshold)}
                  {!confidence.calibrated ? " A� score is uncalibrated" : ""}
                </span>
                <span>raw {prediction.raw_score?.toFixed(3) ?? "n/a"}</span>
              </div>
            </>
          ) : (
            <p className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 text-[11px] leading-5 text-slate-500">
              This outcome is derived from the six bias scores. No direct
              probability is shown because the model does not predict this label.
            </p>
          )}
        </div>
      </div>

      <div className="space-y-5 p-4 sm:p-5">
        <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
          <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
            <Sparkles className="h-3.5 w-3.5" />
            Summary
          </div>
          <p className="mt-1.5 text-sm font-medium leading-6 text-slate-800">
            {explanation.summary}
          </p>
        </div>

        {prediction.evidence.length ? (
          <div>
            <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
              <Quote className="h-3.5 w-3.5" />
              Evidence spans
            </div>
            <div className="mt-2 space-y-2">
              {prediction.evidence.map((span, index) => (
                <blockquote
                  key={`${span.field}-${span.start}-${index}`}
                  className={cn(
                    "rounded-r-lg border-l-4 bg-slate-50 px-3.5 py-2.5 text-sm leading-6 text-slate-700",
                    theme.border,
                  )}
                >
                  <p>“{span.quote}”</p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    {span.field} · influence {span.influence.toFixed(3)}
                  </p>
                </blockquote>
              ))}
            </div>
          </div>
        ) : null}

        {prediction.evidence_uncertain ? (
          <div className="flex gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm leading-6 text-amber-950">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <span>
              Evidence localization was uncertain for this prediction. The model
              signal passed the threshold, but a reliable sentence-level span could
              not be isolated.
            </span>
          </div>
        ) : null}

        {prediction.influential_terms.length ? (
          <div>
            <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
              <ListChecks className="h-3.5 w-3.5" />
              Influential terms
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {prediction.influential_terms.map((term) => (
                <span
                  key={term.term}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2 py-1 font-mono text-[11px] text-slate-600"
                >
                  {term.term}
                  <span className="text-slate-400">
                    {term.weight.toFixed(2)}
                  </span>
                </span>
              ))}
            </div>
            <p className="mt-1.5 text-[11px] leading-5 text-slate-500">
              TF-IDF value × learned coefficient. These are correlational features,
              not causal explanations.
            </p>
          </div>
        ) : null}

        <div className="grid gap-3 md:grid-cols-2">
          <ExplanationBlock
            icon={<Compass className="h-3.5 w-3.5" />}
            title="Why this was flagged"
          >
            {explanation.why}
          </ExplanationBlock>
          <ExplanationBlock
            icon={<ShieldAlert className="h-3.5 w-3.5" />}
            title="Potential impact"
          >
            {explanation.impact}
          </ExplanationBlock>
          <ExplanationBlock
            icon={<ArrowDownRight className="h-3.5 w-3.5" />}
            title="Alternative interpretation"
          >
            {explanation.alternative_interpretation}
          </ExplanationBlock>
          <ExplanationBlock
            icon={<Lightbulb className="h-3.5 w-3.5" />}
            title="What to check next"
          >
            {explanation.recommendation}
          </ExplanationBlock>
          <div className="md:col-span-2">
            <ExplanationBlock
              icon={<TriangleAlert className="h-3.5 w-3.5" />}
              title="Limitations"
              tone="warning"
            >
              {explanation.limitations}
            </ExplanationBlock>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <Badge
            className={
              explanation.generated_by === "llm"
                ? "bg-amber-50 text-amber-800 ring-amber-200"
                : "bg-slate-100 text-slate-600 ring-slate-200"
            }
          >
            {explanation.generated_by === "llm"
              ? "LLM-assisted explanation"
              : explanation.generated_by === "rule"
                ? "Rule-based outcome"
                : "Deterministic template"}
          </Badge>
          {explanation.sources.length ? (
            <details className="text-xs text-slate-500">
              <summary className="cursor-pointer font-medium text-slate-600 hover:text-slate-900">
                {explanation.sources.length} literature source
                {explanation.sources.length === 1 ? "" : "s"}
              </summary>
              <ul className="mt-2 max-w-xl list-disc space-y-1 pl-5">
                {explanation.sources.map((source) => (
                  <li key={source}>{source}</li>
                ))}
              </ul>
            </details>
          ) : null}
        </div>
      </div>
    </article>
  );
}
