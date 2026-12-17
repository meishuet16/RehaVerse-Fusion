import type { ApiErrorBody, ApiSuccess } from '../types/api';

/**
 * Base URL for the RehaVerse API. In development Vite proxies `/api` to the
 * FastAPI server (see vite.config.ts), so the default works without CORS.
 */
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

/** A failed API call, carrying a user-safe message and the server's request id. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;

  constructor(status: number, code: string, message: string, requestId: string | null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }

  /** True when the server could not be reached at all. */
  get isNetworkError(): boolean {
    return this.status === 0;
  }
}

function validRequestId(value: unknown): string | null {
  return typeof value === 'string' && value.trim().length > 0 ? value : null;
}

function isErrorBody(value: unknown): value is Pick<ApiErrorBody, 'error'> {
  return (
    typeof value === 'object' &&
    value !== null &&
    'error' in value &&
    typeof value.error === 'object' &&
    value.error !== null &&
    'code' in value.error &&
    typeof value.error.code === 'string' &&
    'message' in value.error &&
    typeof value.error.message === 'string'
  );
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  return apiRequest<T>(path, { ...init, method: 'GET' });
}

async function requestBody(
  path: string,
  init: RequestInit,
): Promise<{ body: unknown; requestId: string | null }> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { Accept: 'application/json', ...init.headers },
    });
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause;
    throw new ApiError(0, 'NETWORK_UNAVAILABLE', 'The RehaVerse service could not be reached.', null);
  }

  const requestId = validRequestId(response.headers.get('x-request-id'));
  const body: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    if (isErrorBody(body)) {
      const bodyId = 'request_id' in body ? validRequestId(body.request_id) : null;
      throw new ApiError(response.status, body.error.code, body.error.message, bodyId ?? requestId);
    }
    throw new ApiError(
      response.status,
      'UNEXPECTED_RESPONSE',
      'Something went wrong. Please try again.',
      requestId,
    );
  }

  return { body, requestId };
}

/** Read a complete success envelope for consumers that validate the wire contract. */
export interface ApiEnvelope<T> {
  data: T;
  request_id: string | null;
}

export async function apiGetEnvelope<T>(path: string, init?: RequestInit): Promise<ApiEnvelope<T>> {
  return apiEnvelope<T>(path, { ...init, method: 'GET' });
}

export async function apiPostEnvelope<T>(
  path: string,
  data: unknown,
  init?: RequestInit,
): Promise<ApiEnvelope<T>> {
  return apiEnvelope<T>(path, {
    ...init,
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    body: JSON.stringify(data),
  });
}

async function apiEnvelope<T>(path: string, init: RequestInit): Promise<ApiEnvelope<T>> {
  const { body, requestId } = await requestBody(path, init);
  if (
    typeof body !== 'object' ||
    body === null ||
    Array.isArray(body) ||
    !('data' in body) ||
    !('request_id' in body) ||
    !(body.request_id === null || typeof body.request_id === 'string') ||
    Object.keys(body).some((key) => key !== 'data' && key !== 'request_id')
  )
    throw new ApiError(502, 'INVALID_RESPONSE', 'The service returned an invalid response.', requestId);
  return body as ApiEnvelope<T>;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { body, requestId } = await requestBody(path, init);
  if (body === null || typeof body !== 'object' || !('data' in body))
    throw new ApiError(502, 'INVALID_RESPONSE', 'The service returned an invalid response.', requestId);
  return (body as ApiSuccess<T>).data;
}
