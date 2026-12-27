/**
 * format-currency.ts — Shared currency formatting utilities.
 *
 * Centralises all currency symbol lookups and number formatting so that
 * itinerary components, PDF export, and future sharing/printing layouts
 * all produce identical output without duplicating logic.
 *
 * Usage:
 *   import { getCurrencySymbol, formatAmount, formatCurrency } from "@/lib/utils/format-currency";
 *
 *   formatCurrency("INR", 25000)  // → "₹25,000"
 *   formatAmount(1500)            // → "1,500"
 */

// ---------------------------------------------------------------------------
// Currency symbol map
// ---------------------------------------------------------------------------

const CURRENCY_SYMBOLS: Record<string, string> = {
  INR: "₹",
  USD: "$",
  EUR: "€",
  GBP: "£",
  JPY: "¥",
  AUD: "A$",
  CAD: "C$",
  SGD: "S$",
  AED: "د.إ",
  THB: "฿",
} as const;

/**
 * Return the display symbol for a currency code.
 * Falls back to the raw code if not in the map (e.g. "MYR" → "MYR").
 */
export function getCurrencySymbol(currency: string): string {
  return CURRENCY_SYMBOLS[currency] ?? currency;
}

// ---------------------------------------------------------------------------
// Number formatters
// ---------------------------------------------------------------------------

/**
 * Format a numeric amount using the system locale's thousands separator.
 * Returns the number formatted as a string without a currency symbol.
 *
 * @example
 *   formatAmount(25000)       // "25,000"
 *   formatAmount("1500.50")   // "1,500.5"
 */
export function formatAmount(amount: string | number): string {
  return Number(amount).toLocaleString();
}

/**
 * Format an amount with its currency symbol prepended.
 *
 * @example
 *   formatCurrency("INR", 25000)    // "₹25,000"
 *   formatCurrency("USD", 1234.56)  // "$1,234.56"
 */
export function formatCurrency(currency: string, amount: string | number): string {
  return `${getCurrencySymbol(currency)}${formatAmount(amount)}`;
}

/**
 * Format a percentage value (0–100) as a rounded integer string.
 * Clamps to [0, 100].
 *
 * @example
 *   formatPercent(72.4)  // "72%"
 */
export function formatPercent(value: number): string {
  return `${Math.round(Math.min(Math.max(value, 0), 100))}%`;
}

/**
 * Compute a budget utilisation percentage from two amounts.
 * Returns 0 if total is zero to avoid division-by-zero.
 */
export function budgetPercent(amount: string | number, total: string | number): number {
  const numTotal = Number(total);
  if (numTotal <= 0) return 0;
  return Math.min((Number(amount) / numTotal) * 100, 100);
}
