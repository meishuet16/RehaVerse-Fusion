import { describe, expect, it, vi } from 'vitest';
import { ApiError, apiGet, apiGetEnvelope } from '../src/shared/services/apiClient';
import { mockFetchJson } from './utils';

describe('apiClient', () => {
  it('unwraps the success envelope', async () => {
    mockFetchJson({ data: { ok: true }, request_id: 'r1' });
    await expect(apiGet('/anything')).resolves.toEqual({ ok: true });
  });

  it('maps structured errors to ApiError', async () => {
    mockFetchJson({ error: { code: 'NOT_FOUND', message: 'Not found.' }, request_id: 'r2' }, 404);
    const error = await apiGet('/missing').catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, code: 'NOT_FOUND', requestId: 'r2' });
  });

  it.each([
    [{ error: { code: 'UNAUTHENTICATED', message: 'Sign in.' } }, undefined, null],
    [
      { error: { code: 'UNAUTHENTICATED', message: 'Sign in.' }, request_id: 'body-id' },
      'header-id',
      'body-id',
    ],
    [{ error: { code: 'UNAUTHENTICATED', message: 'Sign in.' } }, 'header-id', 'header-id'],
    [{ error: { code: 'UNAUTHENTICATED', message: 'Sign in.' }, request_id: '' }, 'header-id', 'header-id'],
    [{ error: { code: 'UNAUTHENTICATED', message: 'Sign in.' }, request_id: 42 }, undefined, null],
  ])('preserves HTTP error details without requiring a request ID', async (body, header, expectedId) => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(body), {
          status: 401,
          headers: header ? { 'x-request-id': header } : {},
        }),
      ),
    );
    await expect(apiGet('/sessions')).rejects.toMatchObject({
      status: 401,
      code: 'UNAUTHENTICATED',
      message: 'Sign in.',
      requestId: expectedId,
      isNetworkError: false,
    });
  });

  it('rejects malformed errors and incomplete success envelopes', async () => {
    mockFetchJson({ error: { code: 42, message: 'Bad' } }, 401);
    await expect(apiGet('/auth/me')).rejects.toMatchObject({ status: 401, code: 'UNEXPECTED_RESPONSE' });
    mockFetchJson({ data: { ok: true } });
    await expect(apiGetEnvelope('/sessions')).rejects.toMatchObject({ code: 'INVALID_RESPONSE' });
  });

  it('reports network failures without leaking technical details', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    const error = (await apiGet('/x').catch((e: unknown) => e)) as ApiError;
    expect(error.isNetworkError).toBe(true);
    expect(error.message).not.toMatch(/TypeError|fetch/);
  });
});
