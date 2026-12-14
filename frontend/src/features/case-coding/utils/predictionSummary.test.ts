import { mockLabelledPrediction, mockLlmPrediction } from '../api/mockResponses';
import { formatPredictionSummary } from './predictionSummary';

describe('formatPredictionSummary', () => {
  it('counts codes and manual-handling codes', () => {
    expect(formatPredictionSummary([mockLabelledPrediction, mockLlmPrediction])).toBe(
      '2 codes, 1 needs manual handling',
    );
  });

  it('handles zero and plural counts', () => {
    expect(formatPredictionSummary([mockLabelledPrediction])).toBe(
      '1 code, 0 need manual handling',
    );
    expect(formatPredictionSummary([mockLlmPrediction, { ...mockLlmPrediction, code: 'X' }])).toBe(
      '2 codes, 2 need manual handling',
    );
  });
});
