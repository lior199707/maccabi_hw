export const CASE_CODING_ENDPOINTS = {
  health: '/health',
  classify: '/classify',
  visits: '/visits',
} as const;

export const VISITS_QUERY_PARAMS = {
  scope: 'scope',
  limit: 'limit',
} as const;
