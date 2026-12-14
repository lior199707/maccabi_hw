import { ApiError } from './errors';

export const API_BASE_PATH = '/api';
const NETWORK_FAILURE_STATUS = 0;
const NETWORK_FAILURE_MESSAGE = 'Could not reach the backend service.';
const JSON_CONTENT_TYPE = 'application/json';

async function readErrorDetail(response: Response): Promise<string> {
  const fallback = `Request failed with status ${response.status}`;
  try {
    const body: unknown = await response.json();
    if (typeof body === 'object' && body !== null && 'detail' in body) {
      const { detail } = body;
      if (typeof detail === 'string' && detail.length > 0) return detail;
    }
  } catch {
    return fallback;
  }
  return fallback;
}

async function request(path: string, init: RequestInit): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_PATH}${path}`, init);
  } catch {
    throw new ApiError(NETWORK_FAILURE_MESSAGE, NETWORK_FAILURE_STATUS);
  }
  if (!response.ok) {
    throw new ApiError(await readErrorDetail(response), response.status);
  }
  return response.json();
}

export const httpClient = {
  get: (path: string): Promise<unknown> => request(path, { method: 'GET' }),
  post: (path: string, body: unknown): Promise<unknown> =>
    request(path, {
      method: 'POST',
      headers: { 'Content-Type': JSON_CONTENT_TYPE },
      body: JSON.stringify(body),
    }),
};
