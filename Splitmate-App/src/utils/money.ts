/** Formats an amount with the workspace currency, e.g. "CA$12.50" / "$12.50". */
export function formatMoney(amount: number, currencyCode = 'CAD') {
  const value = Number.isFinite(amount) ? amount : 0;
  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency: currencyCode }).format(value);
  } catch {
    return `${currencyCode} ${value.toFixed(2)}`;
  }
}

/**
 * Parses user-typed money ("12", "12.5", "1,234.50"). A comma before the last one or two digits is a
 * decimal comma ("12,50" is 12.50), which is all some phone keypads offer. Returns null when invalid.
 */
export function parseAmount(input: string): number | null {
  const cleaned = input.trim().replace(/,(\d{1,2})$/, '.$1').replace(/,/g, '');
  if (!/^\d*\.?\d+$|^\d+\.$/.test(cleaned)) {
    return null;
  }
  const value = Number(cleaned);
  return Number.isFinite(value) ? Math.round(value * 100) / 100 : null;
}
