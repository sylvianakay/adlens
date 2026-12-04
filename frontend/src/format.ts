// Turn raw numbers from the API into text for the screen.

export function formatEuro(value: number): string {
  return value.toLocaleString("en-IE", { style: "currency", currency: "EUR" });
}

export function formatNumber(value: number): string {
  return value.toLocaleString("en-IE", { maximumFractionDigits: 2 });
}

// 0.0204 -> "2.04%"
export function formatPercent(fraction: number): string {
  return `${(fraction * 100).toFixed(2)}%`;
}

// "2026-11-23" -> "23 Nov 2026"
export function formatDate(isoDate: string): string {
  return new Date(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
