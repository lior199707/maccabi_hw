import type { z } from 'zod';
import type { evaluationReportSchema } from '../schemas/evaluationReport';

export type EvaluationReport = z.infer<typeof evaluationReportSchema>;
export type LevelMetrics = EvaluationReport['full_code'];
