import { ApiError, ResponseValidationError } from '@/lib/api/errors';
import { mockEvaluationReport } from './mockResponses';
import { evaluationRepository } from './repository';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('evaluationRepository', () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('returns the validated report', async () => {
    fetchMock.mockResolvedValue(jsonResponse(mockEvaluationReport));
    await expect(evaluationRepository.getReport()).resolves.toEqual(mockEvaluationReport);
    expect(fetchMock).toHaveBeenCalledWith('/api/evaluation', { method: 'GET' });
  });

  it('resolves to null when no report exists yet (404)', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'No evaluation report' }, 404));
    await expect(evaluationRepository.getReport()).resolves.toBeNull();
  });

  it('rethrows other HTTP errors', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'Server broke' }, 500));
    await expect(evaluationRepository.getReport()).rejects.toMatchObject({
      name: 'ApiError',
      status: 500,
      message: 'Server broke',
    });
  });

  it('rethrows network failures as ApiError', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));
    await expect(evaluationRepository.getReport()).rejects.toBeInstanceOf(ApiError);
  });

  it('rejects a payload that fails validation', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ visits: 1 }));
    await expect(evaluationRepository.getReport()).rejects.toBeInstanceOf(ResponseValidationError);
  });
});
