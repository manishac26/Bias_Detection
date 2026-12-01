import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BookOpen,
  Gauge,
  History,
  Menu,
  ScanEye,
  ScanText,
  X,
} from "lucide-react";
import { api } from "../api";
import type { ModelStatus } from "../types";
import { cn } from "../lib/format";

const navigation = [
  { to: "/analyze", label: "Analyze", icon: ScanText },
  { to: "/history", label: "History", icon: History },
  { to: "/model", label: "Model & evaluation", icon: Gauge },
  { to: "/knowledge", label: "Bias library", icon: BookOpen },
];

function Brand() {
  return (
    <Link to="/analyze" className="flex items-center gap-3">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-700 text-white shadow-sm">
        <ScanEye className="h-5 w-5" aria-hidden="true" />
      </span>
      <span>
        <span className="block text-sm font-semibold tracking-tight text-slate-900">
          BiasLens
        </span>
        <span className="block text-[11px] font-medium uppercase tracking-wide text-slate-500">
          Reasoning review
        </span>
      </span>
    </Link>
  );
}

function ModelIndicator({ status }: { status: ModelStatus | null }) {
  if (!status) {
    return (
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400" />
          Checking model…
        </div>
      </div>
    );
  }

  const available = status.available;
  return (
    <Link
      to="/model"
      className={cn(
        "block rounded-xl border p-3 transition hover:bg-white",
        available
          ? "border-slate-200 bg-slate-50/80"
          : "border-rose-200 bg-rose-50",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="flex items-center gap-2 text-xs font-semibold text-slate-700">
          <span
            className={cn(
              "h-2 w-2 rounded-full",
              available ? "bg-emerald-500" : "bg-rose-500",
            )}
          />
          {available ? "Model ready" : "Model unavailable"}
        </span>
        {status.demonstration_mode && available ? (
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-800">
            Demo
          </span>
        ) : null}
      </div>
      <p className="mt-1.5 truncate font-mono text-[10px] text-slate-500">
        {status.version}
      </p>
      <p className="mt-1 text-[11px] leading-4 text-slate-500">
        {available
          ? `${status.labels.length} supported labels · threshold ${status.threshold.toFixed(2)}`
          : status.message}
      </p>
    </Link>
  );
}

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="space-y-1">
      {navigation.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
                isActive
                  ? "bg-teal-50 text-teal-800 ring-1 ring-inset ring-teal-200"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden="true" />
            {item.label}
          </NavLink>
        );
      })}
    </nav>
  );
}

export default function Layout() {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    let active = true;
    api
      .getModelStatus()
      .then((value) => {
        if (active) setStatus(value);
      })
      .catch(() => {
        if (active) setStatus(null);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-72 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex h-16 items-center border-b border-slate-200 px-5">
          <Brand />
        </div>
        <div className="flex-1 overflow-y-auto p-3">
          <Navigation />
          <div className="mt-6 border-t border-slate-200 pt-4">
            <ModelIndicator status={status} />
          </div>
        </div>
        <div className="border-t border-slate-200 p-4">
          <p className="text-[11px] leading-5 text-slate-500">
            BiasLens analyzes observable wording. It does not diagnose a person,
            infer protected characteristics, or prove that a decision is biased.
          </p>
          <p className="mt-2 text-[11px] font-medium text-slate-400">
            v0.1 · local-first
          </p>
        </div>
      </aside>

      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur lg:hidden">
        <div className="flex h-16 items-center justify-between px-4">
          <Brand />
          <button
            type="button"
            onClick={() => setMenuOpen((value) => !value)}
            className="btn-ghost"
            aria-label={menuOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={menuOpen}
          >
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
        {menuOpen ? (
          <div className="border-t border-slate-200 bg-white px-4 py-4 shadow-lg">
            <Navigation onNavigate={() => setMenuOpen(false)} />
            <div className="mt-4 border-t border-slate-200 pt-4">
              <ModelIndicator status={status} />
            </div>
          </div>
        ) : null}
      </header>

      <div className="lg:pl-72">
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
        <footer className="mx-auto max-w-7xl px-4 pb-8 pt-4 sm:px-6 lg:px-8">
          <p className="border-t border-slate-200 pt-5 text-xs leading-5 text-slate-500">
            BiasLens is a reasoning-review aid. Predictions are probabilistic and
            context-dependent. Highlighted wording is evidence of a textual pattern,
            not proof of bias or a psychological diagnosis.
          </p>
        </footer>
      </div>
    </div>
  );
}
