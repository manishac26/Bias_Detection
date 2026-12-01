import { Link, useLocation } from "react-router-dom";
import { ArrowLeft, Compass, FileQuestion } from "lucide-react";

export default function NotFoundPage() {
  const location = useLocation();

  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <div className="card w-full max-w-lg p-8 text-center">
        <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-100 text-slate-500">
          <FileQuestion className="h-6 w-6" />
        </span>
        <p className="mt-5 text-[11px] font-bold uppercase tracking-[0.18em] text-teal-700">
          404 · Page not found
        </p>
        <h1 className="mt-1 text-2xl font-semibold text-slate-900">
          This page is not part of BiasLens.
        </h1>
        <p className="mt-2 text-sm leading-6 text-slate-500">
          The address{" "}
          <span className="break-all font-mono text-xs text-slate-600">
            {location.pathname}
          </span>{" "}
          does not match a known route. The analysis, history, model, and
          knowledge pages are available from the sidebar.
        </p>
        <div className="mt-6 flex flex-col justify-center gap-2 sm:flex-row">
          <Link to="/analyze" className="btn-primary">
            <ArrowLeft className="h-4 w-4" />
            Go to analyze
          </Link>
          <Link to="/knowledge" className="btn-secondary">
            <Compass className="h-4 w-4" />
            Browse the library
          </Link>
        </div>
      </div>
    </div>
  );
}
