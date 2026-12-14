import { mockClassifyResponse, mockHealth, mockVisit } from '../api/mockResponses';
import { CASE_TEXT_MAX_LENGTH, caseFormSchema } from './caseForm';
import { classifyResponseSchema } from './classifyResponse';
import { healthResponseSchema } from './healthResponse';
import { visitsResponseSchema } from './visitsResponse';

describe('healthResponseSchema', () => {
  it('parses a valid payload including the review threshold', () => {
    expect(healthResponseSchema.parse(mockHealth)).toEqual(mockHealth);
  });

  it('rejects a malformed payload', () => {
    expect(healthResponseSchema.safeParse({ ...mockHealth, indexed_codes: 'many' }).success).toBe(
      false,
    );
  });
});

describe('classifyResponseSchema', () => {
  it('parses a valid payload with null details', () => {
    expect(classifyResponseSchema.parse(mockClassifyResponse)).toEqual(mockClassifyResponse);
  });

  it('defaults missing optional details to null', () => {
    const payload = {
      ...mockClassifyResponse,
      predictions: [
        {
          ...mockClassifyResponse.predictions[0],
          details: { problem_text: 'text' },
        },
      ],
    };
    const parsed = classifyResponseSchema.parse(payload);
    expect(parsed.predictions[0]?.details.reasoning).toBeNull();
  });

  it('accepts an empty predictions list', () => {
    expect(
      classifyResponseSchema.safeParse({ ...mockClassifyResponse, predictions: [] }).success,
    ).toBe(true);
  });

  it('rejects an unknown method', () => {
    const payload = {
      ...mockClassifyResponse,
      predictions: [{ ...mockClassifyResponse.predictions[0], method: 'magic' }],
    };
    expect(classifyResponseSchema.safeParse(payload).success).toBe(false);
  });

  it('rejects the legacy response shape', () => {
    expect(classifyResponseSchema.safeParse({ codes: [], mentions: [] }).success).toBe(false);
  });
});

describe('visitsResponseSchema', () => {
  it('parses labelled and unlabelled visits', () => {
    const unlabelled = { ...mockVisit, visit_id: 'V0007', physician_codes: {} };
    expect(visitsResponseSchema.parse([mockVisit, unlabelled])).toEqual([mockVisit, unlabelled]);
  });

  it('rejects an unknown split', () => {
    expect(visitsResponseSchema.safeParse([{ ...mockVisit, split: 'dev' }]).success).toBe(false);
  });
});

describe('caseFormSchema', () => {
  it('trims and accepts valid text', () => {
    expect(caseFormSchema.parse({ text: '  note  ' })).toEqual({ text: 'note' });
  });

  it('rejects empty and whitespace-only text', () => {
    expect(caseFormSchema.safeParse({ text: '   ' }).success).toBe(false);
  });

  it('rejects text over the maximum length', () => {
    expect(caseFormSchema.safeParse({ text: 'a'.repeat(CASE_TEXT_MAX_LENGTH + 1) }).success).toBe(
      false,
    );
    expect(caseFormSchema.safeParse({ text: 'a'.repeat(CASE_TEXT_MAX_LENGTH) }).success).toBe(true);
  });
});
