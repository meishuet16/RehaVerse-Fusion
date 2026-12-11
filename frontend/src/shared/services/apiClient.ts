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

function isErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === 'object' && value !== null && 'error' in value;
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  return apiRequest<T>(path, { ...init, method: 'GET' });
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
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

  const requestId = response.headers.get('x-request-id');
  const body: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    if (isErrorBody(body)) {
      throw new ApiError(response.status, body.error.code, body.error.message, body.request_id ?? requestId);
    }
    throw new ApiError(
      response.status,
      'UNEXPECTED_RESPONSE',
      'Something went wrong. Please try again.',
      requestId,
    );
  }

  return (body as ApiSuccess<T>).data;
}
