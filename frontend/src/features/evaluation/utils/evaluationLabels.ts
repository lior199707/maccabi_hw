export const TRAINING_EXPOSURE_LABELS: Record<string, string> = {
  code_has_training_example: 'Code has a training example',
  code_never_seen_in_training: 'Code never seen in training',
};

export const METHOD_LABELS: Record<string, string> = {
  labelled_example: 'Labelled example',
  llm_selection: 'LLM selection',
};

export const REVIEW_FLAG_LABELS: Record<string, string> = {
  True: 'Manual handling',
  False: 'Auto-coded',
};

export const AUDIT_KIND_LABELS: Record<string, string> = {
  excludes1: 'Excludes1 conflict',
  unknown_code: 'Unknown code',
};

export function labelFor(labels: Record<string, string>, key: string): string {
  return labels[key] ?? key;
}
