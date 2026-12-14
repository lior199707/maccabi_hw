export const evaluationKeys = {
  all: ['evaluation'] as const,
  report: () => [...evaluationKeys.all, 'report'] as const,
};
