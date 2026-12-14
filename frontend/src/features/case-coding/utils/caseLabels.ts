import type { PredictionMethod, VisitScope } from '../types/caseCoding';

export const METHOD_LABELS: Record<PredictionMethod, string> = {
  labelled_example: 'Labelled example',
  llm_selection: 'LLM selection',
};

export const SCORE_LABELS: Record<PredictionMethod, string> = {
  labelled_example: 'Similarity to a physician-coded visit',
  llm_selection: 'LLM vote agreement',
};

export const SELECTABLE_VISIT_SCOPES = [
  { value: 'test', label: 'Test split' },
  { value: 'unlabelled', label: 'Unlabelled' },
] as const satisfies readonly { value: VisitScope; label: string }[];

export const DEFAULT_VISIT_SCOPE: VisitScope = 'test';

export const REVIEW_STATUS_LABELS = {
  manual: 'Manual handling',
  auto: 'Auto-coded',
} as const;

export const REVIEW_STATUS_EXPLANATION =
  'The score is below the review threshold, so this code needs manual handling.';

export const PHYSICIAN_MATCH_LABELS = {
  matches: 'Matches physicians',
  missing: 'Not in physician codes',
} as const;
