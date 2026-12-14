import { z } from 'zod';

export const VISIT_SCOPES = ['test', 'unlabelled', 'all'] as const;
export const VISIT_SPLITS = ['train', 'test'] as const;

export const visitSchema = z.object({
  visit_id: z.string().min(1),
  note_text: z.string(),
  split: z.enum(VISIT_SPLITS),
  physician_codes: z.record(z.string(), z.array(z.string())),
});

export const visitsResponseSchema = z.array(visitSchema);
