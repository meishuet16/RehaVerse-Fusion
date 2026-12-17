/** Roles as the UI names them. The API sends them upper-case (`TRAINEE`). */
export type Role = 'Trainee' | 'Supervisor' | 'Evaluator';

export interface AuthUser {
  /** Server-issued pseudonym: the only identity the API returns. */
  displayName: string;
  role: Role;
  /** The login the user typed. Known only in the tab that signed in; the API does not return it. */
  email?: string;
}
