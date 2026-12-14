import { z } from 'zod';

export const PREDICTION_METHODS = ['labelled_example', 'llm_selection'] as const;

const nullableDetail = <S extends z.ZodType>(schema: S) => schema.nullable().default(null);

export const predictionDetailsSchema = z.object({
  problem_text: z.string(),
  example_similarity: nullableDetail(z.number()),
  example_visit_id: nullableDetail(z.string()),
  diagnosis_term: nullableDetail(z.string()),
  vote_agreement: nullableDetail(z.number()),
  retrieval_rank: nullableDetail(z.number().int()),
  reasoning: nullableDetail(z.string()),
});

export const predictionSchema = z.object({
  code: z.string().min(1),
  score: z.number().min(0).max(1),
  evidence: z.string(),
  description: z.string(),
  method: z.enum(PREDICTION_METHODS),
  needs_review: z.boolean(),
  details: predictionDetailsSchema,
});

export const classifyResponseSchema = z.object({
  visit_id: z.string().nullable().default(null),
  predictions: z.array(predictionSchema),
  candidate_codes: z.array(z.string()),
});
