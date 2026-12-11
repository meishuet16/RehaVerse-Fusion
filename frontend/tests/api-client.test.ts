import { describe, expect, it, vi } from 'vitest';
import { ApiError, apiGet } from '../src/shared/services/apiClient';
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

  it('reports network failures without leaking technical details', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    const error = (await apiGet('/x').catch((e: unknown) => e)) as ApiError;
    expect(error.isNetworkError).toBe(true);
    expect(error.message).not.toMatch(/TypeError|fetch/);
  });
});
