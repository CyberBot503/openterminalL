/**
 * Formatting utilities for financial data display.
 */

/** Format number with commas: 1234567.89 -> "1,234,567.89" */
export function formatNumber(n: number | null | undefined, decimals = 2): string {
  if (n == null) return "—";
  return n.toLocaleString("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/** Format currency: 1234.5 -> "$1,234.50" */
export function formatCurrency(n: number | null | undefined, decimals = 2): string {
  if (n == null) return "—";
  return "$" + formatNumber(n, decimals);
}

/** Format percentage: 0.1234 -> "12.34%" */
export function formatPercent(n: number | null | undefined, decimals = 2): string {
  if (n == null) return "—";
  // If the value is already in percentage form (> 1 or < -1), don't multiply
  const val = Math.abs(n) > 1 ? n : n * 100;
  return val.toFixed(decimals) + "%";
}

/** Format large numbers: 1234567890 -> "1.23B" */
export function formatCompact(n: number | null | undefined): string {
  if (n == null) return "—";
  const abs = Math.abs(n);
  if (abs >= 1e12) return (n / 1e12).toFixed(2) + "T";
  if (abs >= 1e9) return (n / 1e9).toFixed(2) + "B";
  if (abs >= 1e6) return (n / 1e6).toFixed(2) + "M";
  if (abs >= 1e3) return (n / 1e3).toFixed(2) + "K";
  return n.toFixed(2);
}

/** Return CSS class for positive/negative values */
export function colorClass(n: number | null | undefined): string {
  if (n == null || n === 0) return "text-bb-white";
  return n > 0 ? "text-positive" : "text-negative";
}

/** Format date string for display */
export function formatDate(d: string | null | undefined): string {
  if (!d) return "—";
  try {
    return new Date(d).toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return d;
  }
}
