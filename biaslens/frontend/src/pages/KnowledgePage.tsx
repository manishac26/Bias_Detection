import { useEffect, useMemo, useState } from "react";
import {
  BookOpen,
  CircleHelp,
  ListChecks,
  Quote,
  Search,
  Wrench,
} from "lucide-react";
import { api, errorMessage } from "../api";
import type { BiasInfo } from "../types";
import { cn } from "../lib/format";
import { themeFor } from "../lib/theme";
import { Alert, EmptyState, SectionHeading, Spinner } from "../components/ui";

function BiasCard({ bias }: { bias: BiasInfo }) {
  const theme = themeFor(bias.label);
  const Icon = theme.icon;

  return (
    <article className="card overflow-hidden">
      <div className={cn("border-b px-5 py-4", theme.border, theme.soft)}>
        <div className="flex items-start gap-3">
          <span
            className={cn(
              "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/80 ring-1 ring-inset",
              theme.badge,
            )}
          >
            <Icon className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-slate-900">{bias.name}</h2>
            <p className="mt-0.5 font-mono text-[11px] text-slate-500">
              {bias.label}
            </p>
          </div>
        </div>
      </div>

      <div className="space-y-4 p-5">
        <p className="text-sm leading-6 text-slate-700">{bias.definition}</p>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
            Typical pattern
          </p>
          <p className="mt-1.5 text-sm leading-6 text-slate-700">
            {bias.typical_pattern}
          </p>
        </div>

        <div>
          <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
            <Quote className="h-3.5 w-3.5" />
            Illustrative example
          </div>
          <blockquote className="mt-2 rounded-r-lg border-l-4 border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm italic leading-6 text-slate-600">
            “{bias.example}”
          </blockquote>
        </div>

        <details className="rounded-xl border border-slate-200 px-3.5 py-3">
          <summary className="cursor-pointer text-xs font-semibold text-slate-700">
            Counterexamples, review questions, and techniques
          </summary>
          <div className="mt-3 space-y-4">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                What would weaken the signal
              </p>
              <ul className="mt-1.5 space-y-1.5 text-xs leading-5 text-slate-600">
                {bias.counterexamples.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                <CircleHelp className="h-3.5 w-3.5" />
                Questions to ask
              </p>
              <ul className="mt-1.5 space-y-1.5 text-xs leading-5 text-slate-600">
                {bias.corrective_questions.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                <Wrench className="h-3.5 w-3.5" />
                Review techniques
              </p>
              <ul className="mt-1.5 space-y-1.5 text-xs leading-5 text-slate-600">
                {bias.review_techniques.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </details>

        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-rose-100 bg-rose-50/50 p-3.5">
            <p className="text-[11px] font-bold uppercase tracking-wide text-rose-700">
              Potential impact
            </p>
            <p className="mt-1.5 text-xs leading-5 text-slate-700">
              {bias.potential_impact}
            </p>
          </div>
          <div className="rounded-xl border border-teal-100 bg-teal-50/50 p-3.5">
            <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-teal-700">
              <ListChecks className="h-3.5 w-3.5" />
              Recommendation
            </p>
            <p className="mt-1.5 text-xs leading-5 text-slate-700">
              {bias.recommendation}
            </p>
          </div>
        </div>

        {bias.sources.length ? (
          <details className="text-xs text-slate-500">
            <summary className="cursor-pointer font-medium text-slate-600 hover:text-slate-900">
              {bias.sources.length} literature source
              {bias.sources.length === 1 ? "" : "s"}
            </summary>
            <ul className="mt-2 space-y-1.5 pl-4">
              {bias.sources.map((source) => (
                <li key={source} className="list-disc">
                  {source}
                </li>
              ))}
            </ul>
          </details>
        ) : null}

        {bias.source_note ? (
          <p className="border-t border-slate-100 pt-3 text-[11px] leading-5 text-slate-400">
            {bias.source_note}
          </p>
        ) : null}
      </div>
    </article>
  );
}

export default function KnowledgePage() {
  const [biases, setBiases] = useState<BiasInfo[]>([]);
  const [note, setNote] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getBiases()
      .then((payload) => {
        if (!active) return;
        setBiases(payload.biases);
        setNote(payload.note);
      })
      .catch((caught) => {
        if (active) setError(errorMessage(caught));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return biases;
    return biases.filter((bias) =>
      [
        bias.name,
        bias.label,
        bias.definition,
        bias.typical_pattern,
        bias.example,
      ]
        .join(" ")
        .toLowerCase()
        .includes(needle),
    );
  }, [biases, query]);

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Knowledge library"
        title="Six bias patterns, with review techniques."
        description="These definitions are original summaries written for BiasLens. Each category includes what would weaken the signal, questions to ask, and practical review techniques."
      />

      <Alert tone="info" title="A library, not a diagnostic manual">
        A category describes a reasoning pattern. It is not a personality trait or
        a clinical diagnosis. Support for a pattern depends on context, evidence,
        and wording that may be missing from the supplied text.
      </Alert>

      <div className="relative max-w-xl">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          className="input pl-9"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search definitions, patterns, or examples…"
          aria-label="Search bias library"
        />
      </div>

      {error ? (
        <Alert tone="error" title="Could not load the bias library">
          {error}
        </Alert>
      ) : loading ? (
        <div className="flex items-center gap-2 py-10 text-sm text-slate-500">
          <Spinner />
          Loading library…
        </div>
      ) : filtered.length ? (
        <div className="grid gap-4 xl:grid-cols-2">
          {filtered.map((bias) => (
            <BiasCard key={bias.label} bias={bias} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<BookOpen className="h-5 w-5" />}
          title="No matching entries"
          description={`No category matches “${query}”. Try a broader term such as “evidence”, “estimate”, or “team”.`}
          action={
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setQuery("")}
            >
              Clear search
            </button>
          }
        />
      )}

      {note ? (
        <p className="border-t border-slate-200 pt-4 text-[11px] leading-5 text-slate-400">
          Source note: {note}
        </p>
      ) : null}
    </div>
  );
}
