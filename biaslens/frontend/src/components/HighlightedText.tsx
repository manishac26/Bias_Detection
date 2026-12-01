import { useMemo } from "react";
import type { Prediction } from "../types";
import { cn } from "../lib/format";
import { themeFor } from "../lib/theme";

interface FieldSpan {
  label: string;
  name: string;
  start: number;
  end: number;
  quote: string;
  influence: number;
}

function collectSpans(
  predictions: Prediction[],
  field: "scenario" | "reasoning",
  text: string,
): FieldSpan[] {
  const spans: FieldSpan[] = [];
  for (const prediction of predictions) {
    for (const span of prediction.evidence) {
      if (span.field !== field) continue;
      let start = span.start;
      let end = span.end;
      if (text.slice(start, end) !== span.quote) {
        const found = text.indexOf(span.quote);
        if (found < 0) continue;
        start = found;
        end = found + span.quote.length;
      }
      spans.push({
        label: prediction.label,
        name: prediction.name,
        start,
        end,
        quote: span.quote,
        influence: span.influence,
      });
    }
  }
  spans.sort((a, b) => a.start - b.start || b.end - a.end);
  const merged: FieldSpan[] = [];
  let cursor = 0;
  for (const span of spans) {
    if (span.start < cursor) continue;
    merged.push(span);
    cursor = span.end;
  }
  return merged;
}

function Field({
  label,
  text,
  spans,
}: {
  label: string;
  text: string;
  spans: FieldSpan[];
}) {
  if (!text.trim()) return null;

  if (!spans.length) {
    return (
      <div>
        <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
          {label}
        </p>
        <p className="whitespace-pre-wrap text-[15px] leading-7 text-slate-700">
          {text}
        </p>
      </div>
    );
  }

  const parts: React.ReactNode[] = [];
  let cursor = 0;
  spans.forEach((span, index) => {
    if (span.start > cursor) {
      parts.push(text.slice(cursor, span.start));
    }
    const theme = themeFor(span.label);
    parts.push(
      <mark
        key={`${span.label}-${span.start}-${index}`}
        className={theme.mark}
        title={`${span.name} evidence (influence ${span.influence.toFixed(3)})`}
      >
        {text.slice(span.start, span.end)}
      </mark>,
    );
    cursor = span.end;
  });
  if (cursor < text.length) {
    parts.push(text.slice(cursor));
  }

  return (
    <div>
      <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="whitespace-pre-wrap text-[15px] leading-8 text-slate-700">
        {parts}
      </p>
    </div>
  );
}

export default function HighlightedText({
  scenario,
  reasoning,
  predictions,
}: {
  scenario: string;
  reasoning: string;
  predictions: Prediction[];
}) {
  const scenarioSpans = useMemo(
    () => collectSpans(predictions, "scenario", scenario),
    [predictions, scenario],
  );
  const reasoningSpans = useMemo(
    () => collectSpans(predictions, "reasoning", reasoning),
    [predictions, reasoning],
  );

  const labels = useMemo(() => {
    const seen = new Map<string, string>();
    for (const span of [...scenarioSpans, ...reasoningSpans]) {
      if (!seen.has(span.label)) seen.set(span.label, span.name);
    }
    return Array.from(seen.entries());
  }, [scenarioSpans, reasoningSpans]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
          Wording evidence
        </span>
        {labels.map(([label, name]) => {
          const theme = themeFor(label);
          return (
            <span
              key={label}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset",
                theme.badge,
              )}
            >
              <span className={cn("h-1.5 w-1.5 rounded-full", theme.dot)} />
              {name}
            </span>
          );
        })}
      </div>
      <Field label="Scenario" text={scenario} spans={scenarioSpans} />
      <Field label="Reasoning" text={reasoning} spans={reasoningSpans} />
      <p className="text-xs leading-5 text-slate-500">
        Highlights show where influential n-grams occur. They are evidence of a
        textual pattern, not proof that a decision is biased.
      </p>
    </div>
  );
}
