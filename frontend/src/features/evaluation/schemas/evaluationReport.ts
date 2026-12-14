import { z } from 'zod';

const ratio = z.number().nullable();

const precisionRecallF1Schema = z.object({
  precision: ratio,
  recall: ratio,
  f1: ratio,
});

const levelMetricsSchema = z.object({
  case_count: z.number().int().nonnegative(),
  micro: precisionRecallF1Schema,
  macro: precisionRecallF1Schema,
  exact_match_ratio: ratio,
  mean_jaccard: ratio,
});

const recallBucketSchema = z.object({
  gold_codes: z.number().int().nonnegative(),
  recall: ratio,
});

const precisionBucketSchema = z.object({
  predictions: z.number().int().nonnegative(),
  precision: ratio,
});

const calibrationSchema = z.object({
  count: z.number().int().nonnegative(),
  brier_score: z.number().nullable(),
  expected_calibration_error: z.number().nullable(),
  mean_confidence_when_correct: ratio,
  mean_confidence_when_wrong: ratio,
});

const groundTruthAuditSchema = z.object({
  visits_with_contradiction: z.array(z.string()),
  disagreements_by_kind: z.record(z.string(), z.number().int().nonnegative()),
});

export const evaluationReportSchema = z.object({
  visits: z.number().int().nonnegative(),
  gold_codes: z.number().int().nonnegative(),
  full_code: levelMetricsSchema,
  category: levelMetricsSchema,
  candidate_recall: ratio,
  recall_by_training_exposure: z.record(z.string(), recallBucketSchema),
  precision_by_method: z.record(z.string(), precisionBucketSchema),
  precision_by_review_flag: z.record(z.string(), precisionBucketSchema),
  score_calibration: z.record(z.string(), calibrationSchema),
  physician_recall_of_union: z.record(z.string(), ratio),
  ground_truth_audit: groundTruthAuditSchema,
});
