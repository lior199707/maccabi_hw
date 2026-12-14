import { ApiError, ResponseValidationError } from '@/lib/api/errors';
import { mockClassifyResponse, mockHealth, mockVisit } from './mockResponses';
import { caseCodingRepository } from './repository';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('caseCodingRepository', () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('returns validated health data', async () => {
    fetchMock.mockResolvedValue(jsonResponse(mockHealth));
    await expect(caseCodingRepository.getHealth()).resolves.toEqual(mockHealth);
    expect(fetchMock).toHaveBeenCalledWith('/api/health', { method: 'GET' });
  });

  it('posts note_text with the visit_id and returns the validated classification', async () => {
    fetchMock.mockResolvedValue(jsonResponse(mockClassifyResponse));
    await expect(
      caseCodingRepository.classifyCase({ visit_id: 'V0123', note_text: 'note' }),
    ).resolves.toEqual(mockClassifyResponse);
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/classify',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ visit_id: 'V0123', note_text: 'note' }),
      }),
    );
  });

  it('omits visit_id for a free note', async () => {
    fetchMock.mockResolvedValue(jsonResponse(mockClassifyResponse));
    await caseCodingRepository.classifyCase({ note_text: 'note' });
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/classify',
      expect.objectContaining({ body: JSON.stringify({ note_text: 'note' }) }),
    );
  });

  it('requests visits with the scope and limit', async () => {
    fetchMock.mockResolvedValue(jsonResponse([mockVisit]));
    await expect(caseCodingRepository.getVisits('unlabelled')).resolves.toEqual([mockVisit]);
    expect(fetchMock).toHaveBeenCalledWith('/api/visits?scope=unlabelled&limit=600', {
      method: 'GET',
    });
  });

  it('surfaces the backend detail message on error', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'Model is busy' }, 503));
    await expect(caseCodingRepository.classifyCase({ note_text: 'note' })).rejects.toMatchObject({
      name: 'ApiError',
      message: 'Model is busy',
      status: 503,
    });
  });

  it('falls back to a status message when the error body has no detail', async () => {
    fetchMock.mockResolvedValue(new Response('boom', { status: 500 }));
    await expect(caseCodingRepository.getHealth()).rejects.toThrow(
      'Request failed with status 500',
    );
  });

  it('throws ApiError when the network fails', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));
    await expect(caseCodingRepository.getHealth()).rejects.toBeInstanceOf(ApiError);
  });

  it('rejects a response that fails schema validation', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ codes: [] }));
    await expect(caseCodingRepository.classifyCase({ note_text: 'note' })).rejects.toBeInstanceOf(
      ResponseValidationError,
    );
  });
});
