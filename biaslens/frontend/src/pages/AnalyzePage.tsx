import { useMemo, useRef, useState } from "react";
import {
  ArrowRight,
  BookOpenCheck,
  CircleAlert,
  Highlighter,
  Lightbulb,
  ScanText,
  Sparkles,
  TextCursorInput,
} from "lucide-react";
import { api, errorMessage } from "../api";
import type { AnalysisResponse } from "../types";
import ResultView from "../components/ResultView";
import { Alert, SectionHeading, Spinner } from "../components/ui";

interface Example {
  label: string;
  scenario: string;
  reasoning: string;
}

const examples: Example[] = [
  {
    label: "Availability",
    scenario: "Estimating launch risk.",
    reasoning:
      "I keep seeing stories about AI startups failing, so I assume our launch will fail too, even though our pilot data is strong.",
  },
  {
    label: "Sunk cost",
    scenario: "Reviewing an underperforming project.",
    reasoning:
      "We have already spent two million dollars on this project, so we should keep going even though the forecast is now negative.",
  },
  {
    label: "Anchoring",
    scenario: "Setting a project budget.",
    reasoning:
      "We started the budget at the number the vendor quoted, and all our estimates have stayed close to that initial figure.",
  },
  {
    label: "Balanced",
    scenario: "Choosing a supplier.",
    reasoning:
      "We compared three suppliers on cost, reliability, and support. The scores were close, so we are running a pilot before deciding.",
  },
];

function wordCount(text: string): number {
  return (text.match(/[A-Za-z0-9][A-Za-z0-9'\-]*/g) ?? []).length;
}

export default function AnalyzePage() {
  const [scenario, setScenario] = useState("");
  const [reasoning, setReasoning] = useState("");
  const [alternatives, setAlternatives] = useState("");
  const [criteria, setCriteria] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  const words = useMemo(() => wordCount(reasoning), [reasoning]);
  const canSubmit = Boolean(scenario.trim() || reasoning.trim());
  const shortInput = Boolean(reasoning.trim()) && (reasoning.trim().length < 40 || words < 8);

  const applyExample = (example: Example) => {
    setScenario(example.scenario);
    setReasoning(example.reasoning);
    setAlternatives("");
    setCriteria("");
    setResult(null);
    setError(null);
  };

  const reset = () => {
    setScenario("");
    setReasoning("");
    setAlternatives("");
    setCriteria("");
    setResult(null);
    setError(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!canSubmit || loading) return;
    setLoading(true);
    setError(null);
    try {
      const response = await api.analyze({
        scenario: scenario.trim(),
        reasoning: reasoning.trim(),
        alternatives: alternatives.trim() || undefined,
        criteria: criteria.trim() || undefined,
      });
      setResult(response);
      window.setTimeout(() => {
        resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 80);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Reasoning review"
        title="Examine the reasoning, not the person."
        description="Paste a decision scenario and the reasoning behind it. BiasLens highlights wording associated with six cognitive-bias patterns, shows the evidence, and suggests what to check next."
      />

      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,430px)_minmax(0,1fr)]">
        <div className="space-y-4 xl:sticky xl:top-6">
          <form onSubmit={submit} className="card overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-4">
              <div className="flex items-center gap-2">
                <TextCursorInput className="h-4 w-4 text-teal-700" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Decision reasoning
                </h2>
              </div>
              <p className="mt-1 text-xs leading-5 text-slate-500">
                Write what was considered and why the option was chosen. More
                reasoning produces a more useful review.
              </p>
            </div>

            <div className="space-y-4 p-5">
              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label htmlFor="scenario" className="field-label mb-0">
                    Scenario
                  </label>
                  <span className="text-[11px] text-slate-400">
                    {scenario.length}/5000
                  </span>
                </div>
                <textarea
                  id="scenario"
                  className="input min-h-[86px] resize-y"
                  maxLength={5000}
                  value={scenario}
                  onChange={(event) => setScenario(event.target.value)}
                  placeholder="What decision are you making? e.g. Choosing a supplier for a critical service."
                />
              </div>

              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label htmlFor="reasoning" className="field-label mb-0">
                    Reasoning
                  </label>
                  <span className="text-[11px] text-slate-400">
                    {reasoning.length}/12000 · {words} words
                  </span>
                </div>
                <textarea
                  id="reasoning"
                  className="input min-h-[190px] resize-y"
                  maxLength={12000}
                  value={reasoning}
                  onChange={(event) => setReasoning(event.target.value)}
                  placeholder="Explain the evidence, alternatives, assumptions, and criteria behind the decision."
                />
                {shortInput ? (
                  <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-5 text-amber-700">
                    <CircleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    Very short reasoning may be marked “insufficient context” rather
                    than forced into a category.
                  </p>
                ) : null}
              </div>

              <details className="rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 py-3">
                <summary className="cursor-pointer text-xs font-semibold text-slate-600">
                  Add alternatives and criteria (optional)
                </summary>
                <div className="mt-3 space-y-3">
                  <div>
                    <label htmlFor="alternatives" className="field-label">
                      Alternatives considered
                    </label>
                    <textarea
                      id="alternatives"
                      className="input min-h-[64px] resize-y"
                      maxLength={4000}
                      value={alternatives}
                      onChange={(event) => setAlternatives(event.target.value)}
                      placeholder="Which other options were on the table?"
                    />
                  </div>
                  <div>
                    <label htmlFor="criteria" className="field-label">
                      Decision criteria
                    </label>
                    <textarea
                      id="criteria"
                      className="input min-h-[64px] resize-y"
                      maxLength={4000}
                      value={criteria}
                      onChange={(event) => setCriteria(event.target.value)}
                      placeholder="What criteria or evidence matter most?"
                    />
                  </div>
                </div>
              </details>

              {error ? (
                <Alert tone="error" title="Analysis failed">
                  {error}
                </Alert>
              ) : null}

              <button
                type="submit"
                className="btn-primary w-full"
                disabled={!canSubmit || loading}
              >
                {loading ? <Spinner /> : <ScanText className="h-4 w-4" />}
                {loading ? "Examining reasoning…" : "Analyze reasoning"}
                {!loading ? <ArrowRight className="h-4 w-4" /> : null}
              </button>
              <p className="text-center text-[11px] leading-5 text-slate-400">
                Your text is stored in the local history database. No external LLM
                is called unless the server operator configured one.
              </p>
            </div>
          </form>

          <div className="card p-5">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-teal-700" />
              <h2 className="text-sm font-semibold text-slate-900">
                Try an illustrative example
              </h2>
            </div>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              These examples are synthetic. They show the kind of wording the
              baseline model was trained to recognize.
            </p>
            <div className="mt-3 grid grid-cols-2 gap-2">
              {examples.map((example) => (
                <button
                  key={example.label}
                  type="button"
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-left text-xs font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800"
                  onClick={() => applyExample(example)}
                >
                  {example.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div ref={resultRef} className="min-w-0">
          {result ? (
            <ResultView
              outcome={result.outcome}
              scenario={scenario}
              reasoning={reasoning}
              predictions={result.predictions}
              warnings={result.warnings}
              demonstrationMode={result.demonstration_mode}
              modelVersion={result.model_version}
              modelType={result.model_type}
              llmUsed={result.llm_used}
              disclaimer={result.disclaimer}
              createdAt={result.created_at}
              onReset={reset}
            />
          ) : (
            <div className="space-y-4">
              <div className="card overflow-hidden">
                <div className="border-b border-slate-200 bg-gradient-to-br from-slate-50 to-white px-6 py-8">
                  <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700 ring-1 ring-inset ring-teal-200">
                    <ScanText className="h-5 w-5" />
                  </span>
                  <h2 className="mt-4 text-xl font-semibold text-slate-900">
                    Your analysis will appear here
                  </h2>
                  <p className="mt-2 max-w-lg text-sm leading-6 text-slate-600">
                    Submit reasoning to see detected patterns, calibrated
                    confidence, exact evidence spans, and a review checklist.
                  </p>
                </div>
                <div className="grid gap-4 p-6 sm:grid-cols-3">
                  {[
                    {
                      icon: Highlighter,
                      title: "Exact evidence",
                      text: "The wording that influenced each prediction is highlighted in your own text.",
                    },
                    {
                      icon: BookOpenCheck,
                      title: "Bias-specific context",
                      text: "Each category includes counterexamples and review techniques from the library.",
                    },
                    {
                      icon: Lightbulb,
                      title: "A next step",
                      text: "Practical questions help you test the reasoning instead of accepting a label.",
                    },
                  ].map((item) => {
                    const Icon = item.icon;
                    return (
                      <div key={item.title}>
                        <Icon className="h-4 w-4 text-teal-700" />
                        <h3 className="mt-2 text-sm font-semibold text-slate-900">
                          {item.title}
                        </h3>
                        <p className="mt-1 text-xs leading-5 text-slate-500">
                          {item.text}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>

              <Alert tone="info" title="A limited, text-based signal">
                BiasLens can miss context, irony, or unstated evidence. A detected
                pattern is a prompt for review, not a conclusion about a person or
                decision.
              </Alert>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
