import { z } from 'zod';

export const CASE_TEXT_MAX_LENGTH = 20000;

export const caseFormSchema = z.object({
  text: z
    .string()
    .trim()
    .min(1, 'Case text is required')
    .max(CASE_TEXT_MAX_LENGTH, `Case text must be at most ${CASE_TEXT_MAX_LENGTH} characters`),
});
