import {
  AlertTriangle,
  Anchor,
  CircleCheck,
  CircleHelp,
  Gauge,
  Hourglass,
  Megaphone,
  ScanEye,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { Outcome } from "../types";

export interface LabelTheme {
  icon: LucideIcon;
  badge: string;
  mark: string;
  bar: string;
  dot: string;
  soft: string;
  text: string;
  border: string;
}

const fallback: LabelTheme = {
  icon: CircleHelp,
  badge: "bg-slate-100 text-slate-700 ring-slate-200",
  mark: "bg-slate-200/80",
  bar: "bg-slate-500",
  dot: "bg-slate-500",
  soft: "bg-slate-50",
  text: "text-slate-700",
  border: "border-slate-200",
};

export const labelTheme: Record<string, LabelTheme> = {
  confirmation_bias: {
    icon: ScanEye,
    badge: "bg-amber-50 text-amber-800 ring-amber-200",
    mark: "bg-amber-200/80",
    bar: "bg-amber-500",
    dot: "bg-amber-500",
    soft: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-200",
  },
  anchoring_bias: {
    icon: Anchor,
    badge: "bg-sky-50 text-sky-800 ring-sky-200",
    mark: "bg-sky-200/80",
    bar: "bg-sky-500",
    dot: "bg-sky-500",
    soft: "bg-sky-50",
    text: "text-sky-800",
    border: "border-sky-200",
  },
  availability_heuristic: {
    icon: Megaphone,
    badge: "bg-indigo-50 text-indigo-800 ring-indigo-200",
    mark: "bg-indigo-200/80",
    bar: "bg-indigo-500",
    dot: "bg-indigo-500",
    soft: "bg-indigo-50",
    text: "text-indigo-800",
    border: "border-indigo-200",
  },
  overconfidence_bias: {
    icon: Gauge,
    badge: "bg-rose-50 text-rose-800 ring-rose-200",
    mark: "bg-rose-200/80",
    bar: "bg-rose-500",
    dot: "bg-rose-500",
    soft: "bg-rose-50",
    text: "text-rose-800",
    border: "border-rose-200",
  },
  in_group_bias: {
    icon: Users,
    badge: "bg-emerald-50 text-emerald-800 ring-emerald-200",
    mark: "bg-emerald-200/80",
    bar: "bg-emerald-500",
    dot: "bg-emerald-500",
    soft: "bg-emerald-50",
    text: "text-emerald-800",
    border: "border-emerald-200",
  },
  sunk_cost_fallacy: {
    icon: Hourglass,
    badge: "bg-orange-50 text-orange-800 ring-orange-200",
    mark: "bg-orange-200/80",
    bar: "bg-orange-500",
    dot: "bg-orange-500",
    soft: "bg-orange-50",
    text: "text-orange-800",
    border: "border-orange-200",
  },
  no_clear_bias: {
    icon: CircleCheck,
    badge: "bg-teal-50 text-teal-800 ring-teal-200",
    mark: "bg-teal-200/80",
    bar: "bg-teal-500",
    dot: "bg-teal-500",
    soft: "bg-teal-50",
    text: "text-teal-800",
    border: "border-teal-200",
  },
  insufficient_context: {
    icon: CircleHelp,
    badge: "bg-slate-100 text-slate-700 ring-slate-200",
    mark: "bg-slate-200/80",
    bar: "bg-slate-500",
    dot: "bg-slate-500",
    soft: "bg-slate-50",
    text: "text-slate-700",
    border: "border-slate-200",
  },
};

export function themeFor(label: string): LabelTheme {
  return labelTheme[label] ?? fallback;
}

export interface OutcomeTheme {
  label: string;
  shortLabel: string;
  description: string;
  icon: LucideIcon;
  badge: string;
  dot: string;
  text: string;
  soft: string;
  border: string;
}

export const outcomeTheme: Record<Outcome, OutcomeTheme> = {
  bias_detected: {
    label: "Bias pattern detected",
    shortLabel: "Pattern detected",
    description: "At least one category passed its decision threshold.",
    icon: AlertTriangle,
    badge: "bg-rose-50 text-rose-700 ring-rose-200",
    dot: "bg-rose-500",
    text: "text-rose-700",
    soft: "bg-rose-50",
    border: "border-rose-200",
  },
  no_clear_bias: {
    label: "No clear bias detected",
    shortLabel: "No clear pattern",
    description:
      "No category passed its threshold. This is a limited negative result, not a certificate of objectivity.",
    icon: CircleCheck,
    badge: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    dot: "bg-emerald-500",
    text: "text-emerald-700",
    soft: "bg-emerald-50",
    border: "border-emerald-200",
  },
  insufficient_context: {
    label: "Insufficient context",
    shortLabel: "Add more detail",
    description:
      "The text is too short or too vague for a reliable text-pattern assessment.",
    icon: CircleHelp,
    badge: "bg-slate-100 text-slate-700 ring-slate-200",
    dot: "bg-slate-500",
    text: "text-slate-700",
    soft: "bg-slate-50",
    border: "border-slate-200",
  },
};

export function outcomeFor(outcome: string): OutcomeTheme {
  return outcomeTheme[outcome as Outcome] ?? outcomeTheme.insufficient_context;
}
