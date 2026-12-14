import { httpClient } from '@/lib/api/httpClient';
import { parseResponse } from '@/lib/api/parseResponse';
import { classifyResponseSchema } from '../schemas/classifyResponse';
import { healthResponseSchema } from '../schemas/healthResponse';
import { visitsResponseSchema } from '../schemas/visitsResponse';
import type {
  ClassifyRequest,
  ClassifyResponse,
  HealthResponse,
  Visit,
  VisitScope,
} from '../types/caseCoding';
import { CASE_CODING_ENDPOINTS, VISITS_QUERY_PARAMS } from './endpoints';

export const VISITS_LIMIT = 600;

export const caseCodingRepository = {
  async getHealth(): Promise<HealthResponse> {
    const raw = await httpClient.get(CASE_CODING_ENDPOINTS.health);
    return parseResponse(healthResponseSchema, raw, CASE_CODING_ENDPOINTS.health);
  },

  async classifyCase(payload: ClassifyRequest): Promise<ClassifyResponse> {
    const raw = await httpClient.post(CASE_CODING_ENDPOINTS.classify, payload);
    return parseResponse(classifyResponseSchema, raw, CASE_CODING_ENDPOINTS.classify);
  },

  async getVisits(scope: VisitScope, limit: number = VISITS_LIMIT): Promise<Visit[]> {
    const query = new URLSearchParams({
      [VISITS_QUERY_PARAMS.scope]: scope,
      [VISITS_QUERY_PARAMS.limit]: String(limit),
    });
    const raw = await httpClient.get(`${CASE_CODING_ENDPOINTS.visits}?${query.toString()}`);
    return parseResponse(visitsResponseSchema, raw, CASE_CODING_ENDPOINTS.visits);
  },
};
