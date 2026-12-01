import type { Prediction } from "../types";

export function cn(...values: Array<string | false | null | undefined>): string {
  return values.filter(Boolean).join(" ");
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "Unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${Math.round(value * 100)}%`;
}

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat().format(value);
}

export function titleCase(value: string): string {
  return value
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export function truncate(value: string, length = 180): string {
  if (value.length <= length) return value;
  return `${value.slice(0, length).trimEnd()}…`;
}

export function confidenceOf(prediction: Prediction): {
  value: number | null;
  label: string;
  calibrated: boolean;
} {
  if (prediction.calibrated && prediction.confidence !== null) {
    return {
      value: prediction.confidence,
      label: "Calibrated confidence",
      calibrated: true,
    };
  }
  if (prediction.probability !== null) {
    return {
      value: prediction.probability,
      label: "Uncalibrated model score",
      calibrated: false,
    };
  }
  return {
    value: null,
    label: "Derived outcome",
    calibrated: false,
  };
}

export function clamp(value: number, min = 0, max = 1): number {
  return Math.min(max, Math.max(min, value));
}
