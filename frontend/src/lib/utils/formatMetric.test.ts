import { formatDecimal, formatPercent } from './formatMetric';

describe('formatPercent', () => {
  it('formats a ratio with one decimal by default', () => {
    expect(formatPercent(0.7716535)).toBe('77.2%');
    expect(formatPercent(1)).toBe('100.0%');
  });

  it('supports whole-number percentages', () => {
    expect(formatPercent(0.93, 0)).toBe('93%');
  });

  it('returns n/a for null', () => {
    expect(formatPercent(null)).toBe('n/a');
  });
});

describe('formatDecimal', () => {
  it('formats with three decimals by default', () => {
    expect(formatDecimal(0.36942675)).toBe('0.369');
  });

  it('returns n/a for null', () => {
    expect(formatDecimal(null)).toBe('n/a');
  });
});
