import { apiGet, apiRequest, ApiError } from '../../shared/services/apiClient';
import type { AuthUser, Role } from './types';

interface IdentityDto {
  pseudonym: string;
  role: 'TRAINEE' | 'SUPERVISOR' | 'EVALUATOR';
}

const ROLE: Record<IdentityDto['role'], Role> = {
  TRAINEE: 'Trainee',
  SUPERVISOR: 'Supervisor',
  EVALUATOR: 'Evaluator',
};

function toUser(dto: IdentityDto, email?: string): AuthUser {
  return { displayName: dto.pseudonym, role: ROLE[dto.role], email };
}

/** Returns the signed-in user, or null when the credentials are rejected. Other failures throw ApiError. */
export async function login(email: string, password: string): Promise<AuthUser | null> {
  try {
    const identity = await apiRequest<IdentityDto>('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ login: email.trim(), password }),
    });
    return toUser(identity, email.trim());
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

/** Returns the user the cookie belongs to, or null when there is no valid session. */
export async function fetchCurrentUser(): Promise<AuthUser | null> {
  try {
    return toUser(await apiGet<IdentityDto>('/auth/me'));
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export async function logout(): Promise<void> {
  await apiRequest<{ logged_out: boolean }>('/auth/logout', { method: 'POST' });
}
