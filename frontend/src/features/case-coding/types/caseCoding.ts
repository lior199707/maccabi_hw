import type { z } from 'zod';
import type { caseFormSchema } from '../schemas/caseForm';
import type {
  classifyResponseSchema,
  PREDICTION_METHODS,
  predictionDetailsSchema,
  predictionSchema,
} from '../schemas/classifyResponse';
import type { healthResponseSchema } from '../schemas/healthResponse';
import type { VISIT_SCOPES, visitSchema } from '../schemas/visitsResponse';

export type CaseFormValues = z.input<typeof caseFormSchema>;
export type ValidatedCase = z.output<typeof caseFormSchema>;
export interface ClassifyRequest {
  visit_id?: string;
  note_text: string;
}

export type HealthResponse = z.infer<typeof healthResponseSchema>;
export type ClassifyResponse = z.infer<typeof classifyResponseSchema>;
export type Prediction = z.infer<typeof predictionSchema>;
export type PredictionDetails = z.infer<typeof predictionDetailsSchema>;
export type PredictionMethod = (typeof PREDICTION_METHODS)[number];

export type Visit = z.infer<typeof visitSchema>;
export type VisitScope = (typeof VISIT_SCOPES)[number];
export type PhysicianCodes = Visit['physician_codes'];
