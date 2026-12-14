import type { VisitScope } from '../types/caseCoding';

export const caseCodingKeys = {
  all: ['case-coding'] as const,
  health: () => [...caseCodingKeys.all, 'health'] as const,
  classify: () => [...caseCodingKeys.all, 'classify'] as const,
  visits: (scope: VisitScope) => [...caseCodingKeys.all, 'visits', scope] as const,
};
