import { z } from 'zod';

export const healthResponseSchema = z.object({
  status: z.string(),
  llm_model: z.string(),
  embedding_model: z.string(),
  reranker_enabled: z.boolean(),
  indexed_codes: z.number().int().nonnegative(),
  review_score_threshold: z.number().min(0).max(1),
});
