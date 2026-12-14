const PERCENT_SCALE = 100;
const NOT_AVAILABLE = 'n/a';
const DEFAULT_PERCENT_DIGITS = 1;
const DEFAULT_DECIMAL_DIGITS = 3;

export function formatPercent(
  ratio: number | null,
  fractionDigits: number = DEFAULT_PERCENT_DIGITS,
): string {
  if (ratio === null) return NOT_AVAILABLE;
  return `${(ratio * PERCENT_SCALE).toFixed(fractionDigits)}%`;
}

export function formatDecimal(
  value: number | null,
  fractionDigits: number = DEFAULT_DECIMAL_DIGITS,
): string {
  if (value === null) return NOT_AVAILABLE;
  return value.toFixed(fractionDigits);
}
