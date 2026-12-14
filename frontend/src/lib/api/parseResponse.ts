import type { z } from 'zod';
import { ResponseValidationError } from './errors';

export function parseResponse<S extends z.ZodType>(
  schema: S,
  raw: unknown,
  source: string,
): z.output<S> {
  const result = schema.safeParse(raw);
  if (!result.success) {
    throw new ResponseValidationError(
      `Unexpected response from ${source}: ${result.error.issues.map((issue) => issue.path.join('.')).join(', ')}`,
    );
  }
  return result.data;
}
