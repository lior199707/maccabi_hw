import type { Prediction } from '../types/caseCoding';

export function formatPredictionSummary(predictions: readonly Prediction[]): string {
  const total = predictions.length;
  const manual = predictions.filter((prediction) => prediction.needs_review).length;
  const codeNoun = total === 1 ? 'code' : 'codes';
  const manualVerb = manual === 1 ? 'needs' : 'need';
  return `${total} ${codeNoun}, ${manual} ${manualVerb} manual handling`;
}
