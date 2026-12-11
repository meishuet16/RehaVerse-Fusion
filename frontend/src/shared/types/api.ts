/** Response envelope used by every `/api/v1` endpoint. */
export interface ApiSuccess<T> {
  data: T;
  request_id: string;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
  request_id: string | null;
}
