import { ApiError, HTTP_STATUS_NOT_FOUND } from '@/lib/api/errors';
import { httpClient } from '@/lib/api/httpClient';
import { parseResponse } from '@/lib/api/parseResponse';
import { evaluationReportSchema } from '../schemas/evaluationReport';
import type { EvaluationReport } from '../types/evaluation';
import { EVALUATION_ENDPOINTS } from './endpoints';

export const evaluationRepository = {
  /** Resolves to null when the backend has no saved report yet (HTTP 404). */
  async getReport(): Promise<EvaluationReport | null> {
    let raw: unknown;
    try {
      raw = await httpClient.get(EVALUATION_ENDPOINTS.report);
    } catch (error) {
      if (error instanceof ApiError && error.status === HTTP_STATUS_NOT_FOUND) return null;
      throw error;
    }
    return parseResponse(evaluationReportSchema, raw, EVALUATION_ENDPOINTS.report);
  },
};
