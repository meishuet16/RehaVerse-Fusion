import { apiGet, apiRequest } from './apiClient';
import type {
  AnalysisSubmission,
  DeletionReceipt,
  SessionCreate,
  SessionCreated,
  SessionView,
} from './sharedContract';

function post<T>(path: string, body?: unknown): Promise<T> {
  return apiRequest<T>(path, {
    method: 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

const sessionPath = (sessionId: string) => `/sessions/${encodeURIComponent(sessionId)}`;

export const listSessions = (signal?: AbortSignal) => apiGet<SessionView[]>('/sessions', { signal });
export const getSession = (sessionId: string, signal?: AbortSignal) =>
  apiGet<SessionView>(sessionPath(sessionId), { signal });

/** Idempotent on `idempotency_key`: a retry returns the same session. */
export const createSession = (body: SessionCreate) => post<SessionCreated>('/sessions', body);

/** Runs the quality gate and analysis on the server and stores an immutable snapshot. */
export const analyseSession = (sessionId: string, body: AnalysisSubmission) =>
  post<SessionView>(`${sessionPath(sessionId)}/analyse`, body);

/** Commits the analysed session to the saved history. Safe to repeat. */
export const saveSession = (sessionId: string) => post<SessionView>(`${sessionPath(sessionId)}/save`);

export interface ConsentView {
  session_id: string;
  consent_version: string;
  granted_at: string;
  revoked_at: string | null;
  active: boolean;
}

/** Withdraws the consent given by saving: replay and supervisor review of this attempt close at once. */
export const revokeConsent = (sessionId: string) =>
  post<ConsentView>(`${sessionPath(sessionId)}/consent/revoke`);

/** Deletes the session and everything linked to it. */
export const deleteSession = (sessionId: string) =>
  apiRequest<DeletionReceipt>(sessionPath(sessionId), { method: 'DELETE' });
