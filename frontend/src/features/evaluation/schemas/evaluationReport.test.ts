import { mockEvaluationReport } from '../api/mockResponses';
import { evaluationReportSchema } from './evaluationReport';

describe('evaluationReportSchema', () => {
  it('parses the real report example', () => {
    expect(evaluationReportSchema.parse(mockEvaluationReport)).toEqual(mockEvaluationReport);
  });

  it('accepts null ratios inside the maps', () => {
    const payload = {
      ...mockEvaluationReport,
      precision_by_method: { llm_selection: { predictions: 0, precision: null } },
      physician_recall_of_union: { DR_A: null },
    };
    expect(evaluationReportSchema.safeParse(payload).success).toBe(true);
  });

  it('tolerates extra keys', () => {
    const payload = { ...mockEvaluationReport, extra_metric: 1 };
    expect(evaluationReportSchema.safeParse(payload).success).toBe(true);
  });

  it('rejects a malformed report', () => {
    const incomplete = { ...mockEvaluationReport, ground_truth_audit: undefined };
    expect(evaluationReportSchema.safeParse(incomplete).success).toBe(false);
    expect(
      evaluationReportSchema.safeParse({ ...mockEvaluationReport, visits: 'many' }).success,
    ).toBe(false);
  });
});
