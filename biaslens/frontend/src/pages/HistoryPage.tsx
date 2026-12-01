import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  Eye,
  History,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { api, errorMessage } from "../api";
import type { AnalysisSummary, StoredAnalysis } from "../types";
import { formatDate, titleCase, truncate } from "../lib/format";
import { themeFor } from "../lib/theme";
import ResultView from "../components/ResultView";
import {
  Alert,
  EmptyState,
  OutcomeBadge,
  SectionHeading,
  Spinner,
} from "../components/ui";

const labels = [
  { value: "", label: "All labels" },
  { value: "confirmation_bias", label: "Confirmation bias" },
  { value: "anchoring_bias", label: "Anchoring bias" },
  { value: "availability_heuristic", label: "Availability heuristic" },
  { value: "overconfidence_bias", label: "Overconfidence bias" },
  { value: "in_group_bias", label: "In-group bias" },
  { value: "sunk_cost_fallacy", label: "Sunk-cost fallacy" },
  { value: "no_clear_bias", label: "No clear bias" },
  { value: "insufficient_context", label: "Insufficient context" },
];

const PAGE_SIZE = 8;

export default function HistoryPage() {
  const [items, setItems] = useState<AnalysisSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [queryInput, setQueryInput] = useState("");
  const [query, setQuery] = useState("");
  const [label, setLabel] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<StoredAnalysis | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getAnalyses({ page, pageSize: PAGE_SIZE, q: query, label })
      .then((payload) => {
        if (!active) return;
        setItems(payload.items);
        setTotal(payload.total);
        setPages(Math.max(1, payload.pages));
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
  }, [page, query, label, refreshKey]);

  useEffect(() => {
    if (!selectedId) return;
    let active = true;
    setDetailLoading(true);
    setDetailError(null);
    setDetail(null);
    api
      .getAnalysis(selectedId)
      .then((payload) => {
        if (active) setDetail(payload);
      })
      .catch((caught) => {
        if (active) setDetailError(errorMessage(caught));
      })
      .finally(() => {
        if (active) setDetailLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelectedId(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [selectedId]);

  const applySearch = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPage(1);
    setQuery(queryInput.trim());
  };

  const clearFilters = () => {
    setQueryInput("");
    setQuery("");
    setLabel("");
    setPage(1);
  };

  const remove = async (id: string) => {
    if (!window.confirm("Delete this stored analysis? This cannot be undone.")) {
      return;
    }
    setDeletingId(id);
    try {
      await api.deleteAnalysis(id);
      if (selectedId === id) setSelectedId(null);
      if (items.length === 1 && page > 1) {
        setPage((value) => value - 1);
      } else {
        setRefreshKey((value) => value + 1);
      }
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setDeletingId(null);
    }
  };

  const activeFilters = Boolean(query || label);

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Local history"
        title="Stored analyses"
        description="Every analysis is saved in the local SQLite database. Review previous reasoning, filter by label, or remove records you no longer need."
        actions={
          <Link to="/analyze" className="btn-primary">
            New analysis
          </Link>
        }
      />

      <div className="card p-4">
        <form onSubmit={applySearch} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              className="input pl-9"
              value={queryInput}
              onChange={(event) => setQueryInput(event.target.value)}
              placeholder="Search scenario or reasoning…"
              aria-label="Search analyses"
            />
          </div>
          <select
            className="input sm:w-56"
            value={label}
            onChange={(event) => {
              setLabel(event.target.value);
              setPage(1);
            }}
            aria-label="Filter by label"
          >
            {labels.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          <button type="submit" className="btn-secondary">
            Search
          </button>
          {activeFilters ? (
            <button type="button" className="btn-ghost" onClick={clearFilters}>
              <X className="h-4 w-4" />
              Clear
            </button>
          ) : null}
        </form>
        <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
          <span>
            {total} stored {total === 1 ? "analysis" : "analyses"}
            {activeFilters ? " matching filters" : ""}
          </span>
          <span>Page {page} of {pages}</span>
        </div>
      </div>

      {error ? (
        <Alert tone="error" title="Could not load history">
          {error}
        </Alert>
      ) : null}

      {loading ? (
        <div className="space-y-3">
          {[0, 1, 2].map((index) => (
            <div key={index} className="card h-28 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : items.length ? (
        <div className="space-y-3">
          {items.map((item) => (
            <article
              key={item.id}
              className="card flex flex-col gap-4 p-4 transition hover:border-slate-300 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <OutcomeBadge outcome={item.outcome} compact />
                  <span className="text-xs text-slate-400">
                    {formatDate(item.created_at)}
                  </span>
                  {item.llm_used ? (
                    <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-700 ring-1 ring-inset ring-amber-200">
                      LLM-assisted
                    </span>
                  ) : null}
                </div>
                <p className="mt-2 text-sm font-medium leading-6 text-slate-800">
                  {truncate(item.scenario_preview || "No scenario preview", 220)}
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {item.labels.map((value) => {
                    const theme = themeFor(value);
                    return (
                      <span
                        key={value}
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ring-1 ring-inset ${theme.badge}`}
                      >
                        {titleCase(value)}
                      </span>
                    );
                  })}
                </div>
                <p className="mt-2 truncate font-mono text-[10px] text-slate-400">
                  {item.model_version}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setSelectedId(item.id)}
                >
                  <Eye className="h-4 w-4" />
                  View
                </button>
                <button
                  type="button"
                  className="btn-ghost text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                  onClick={() => remove(item.id)}
                  disabled={deletingId === item.id}
                  aria-label="Delete analysis"
                >
                  {deletingId === item.id ? (
                    <Spinner />
                  ) : (
                    <Trash2 className="h-4 w-4" />
                  )}
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<History className="h-5 w-5" />}
          title={activeFilters ? "No analyses match these filters" : "No analyses yet"}
          description={
            activeFilters
              ? "Try a broader search or clear the label filter."
              : "Analyze a decision to create your first stored report. History stays on this machine."
          }
          action={
            activeFilters ? (
              <button type="button" className="btn-secondary" onClick={clearFilters}>
                Clear filters
              </button>
            ) : (
              <Link to="/analyze" className="btn-primary">
                Analyze reasoning
              </Link>
            )
          }
        />
      )}

      {pages > 1 ? (
        <div className="flex items-center justify-center gap-3">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setPage((value) => Math.max(1, value - 1))}
            disabled={page <= 1}
          >
            <ChevronLeft className="h-4 w-4" />
            Previous
          </button>
          <span className="text-xs font-medium text-slate-500">
            {page} / {pages}
          </span>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setPage((value) => Math.min(pages, value + 1))}
            disabled={page >= pages}
          >
            Next
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      ) : null}

      {selectedId ? (
        <div
          className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/45 p-4 sm:p-6"
          role="dialog"
          aria-modal="true"
          aria-label="Stored analysis detail"
          onClick={() => setSelectedId(null)}
        >
          <div
            className="mx-auto my-2 w-full max-w-4xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="mb-2 flex justify-end">
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setSelectedId(null)}
              >
                <X className="h-4 w-4" />
                Close
              </button>
            </div>
            {detailLoading ? (
              <div className="card flex items-center justify-center gap-2 px-6 py-16 text-sm text-slate-500">
                <Spinner />
                Loading stored analysis…
              </div>
            ) : detailError ? (
              <Alert tone="error" title="Could not load analysis">
                {detailError}
              </Alert>
            ) : detail ? (
              <ResultView
                outcome={detail.outcome}
                scenario={detail.scenario}
                reasoning={detail.reasoning}
                predictions={detail.predictions}
                warnings={detail.warnings}
                demonstrationMode={detail.demonstration_mode}
                modelVersion={detail.model_version}
                llmUsed={detail.llm_used}
                disclaimer={detail.disclaimer}
                createdAt={detail.created_at}
                onReset={() => setSelectedId(null)}
              />
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
