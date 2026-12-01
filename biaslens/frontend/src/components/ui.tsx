import { useState, type ReactNode } from "react";
import {
  Check,
  CheckCircle2,
  Copy,
  Info,
  Loader2,
  TriangleAlert,
  XCircle,
} from "lucide-react";
import { cn, clamp } from "../lib/format";
import { outcomeFor } from "../lib/theme";
import type { Outcome } from "../types";

export function Badge({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ring-1 ring-inset",
        className,
      )}
    >
      {children}
    </span>
  );
}

export function OutcomeBadge({
  outcome,
  compact = false,
}: {
  outcome: Outcome | string;
  compact?: boolean;
}) {
  const theme = outcomeFor(outcome);
  const Icon = theme.icon;
  return (
    <Badge className={theme.badge}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {compact ? theme.shortLabel : theme.label}
    </Badge>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <Loader2
      className={cn("h-4 w-4 animate-spin", className)}
      aria-hidden="true"
    />
  );
}

type AlertTone = "info" | "warning" | "error" | "success";

const alertStyles: Record<AlertTone, { wrap: string; icon: ReactNode }> = {
  info: {
    wrap: "border-sky-200 bg-sky-50 text-sky-900",
    icon: <Info className="h-4 w-4 text-sky-600" />,
  },
  warning: {
    wrap: "border-amber-200 bg-amber-50 text-amber-950",
    icon: <TriangleAlert className="h-4 w-4 text-amber-600" />,
  },
  error: {
    wrap: "border-rose-200 bg-rose-50 text-rose-950",
    icon: <XCircle className="h-4 w-4 text-rose-600" />,
  },
  success: {
    wrap: "border-emerald-200 bg-emerald-50 text-emerald-950",
    icon: <CheckCircle2 className="h-4 w-4 text-emerald-600" />,
  },
};

export function Alert({
  tone = "info",
  title,
  children,
  className,
}: {
  tone?: AlertTone;
  title?: string;
  children?: ReactNode;
  className?: string;
}) {
  const style = alertStyles[tone];
  return (
    <div
      className={cn(
        "flex gap-3 rounded-xl border px-3.5 py-3 text-sm leading-6",
        style.wrap,
        className,
      )}
    >
      <span className="mt-0.5 shrink-0">{style.icon}</span>
      <div className="min-w-0">
        {title ? <p className="font-semibold">{title}</p> : null}
        {children ? <div className={title ? "mt-0.5" : ""}>{children}</div> : null}
      </div>
    </div>
  );
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {eyebrow ? (
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-teal-700">
            {eyebrow}
          </p>
        ) : null}
        <h1 className="mt-1 text-2xl font-semibold text-slate-900 sm:text-3xl">
          {title}
        </h1>
        {description ? (
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            {description}
          </p>
        ) : null}
      </div>
      {actions ? <div className="shrink-0">{actions}</div> : null}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="card flex flex-col items-center justify-center px-6 py-12 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-100 text-slate-500">
        {icon}
      </div>
      <h3 className="mt-4 text-sm font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 max-w-md text-sm leading-6 text-slate-500">
        {description}
      </p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function ProbabilityBar({
  value,
  threshold,
  colorClass,
  label,
}: {
  value: number;
  threshold: number;
  colorClass: string;
  label: string;
}) {
  return (
    <div
      className="relative h-2.5 w-full overflow-hidden rounded-full bg-slate-100"
      role="img"
      aria-label={label}
    >
      <div
        className={cn("h-full rounded-full transition-all duration-500", colorClass)}
        style={{ width: `${clamp(value) * 100}%` }}
      />
      <span
        className="absolute top-0 h-full w-0.5 bg-slate-700/70"
        style={{ left: `${clamp(threshold) * 100}%` }}
        title={`Decision threshold ${Math.round(threshold * 100)}%`}
      />
    </div>
  );
}

export function CopyButton({ text, label = "Copy JSON" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <button type="button" className="btn-secondary" onClick={copy}>
      {copied ? (
        <Check className="h-4 w-4 text-emerald-600" />
      ) : (
        <Copy className="h-4 w-4" />
      )}
      {copied ? "Copied" : label}
    </button>
  );
}

export function InlineStat({
  label,
  value,
  hint,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
}) {
  return (
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 text-sm font-semibold text-slate-900">{value}</p>
      {hint ? <p className="mt-0.5 text-xs text-slate-500">{hint}</p> : null}
    </div>
  );
}
