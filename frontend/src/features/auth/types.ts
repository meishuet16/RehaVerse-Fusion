/** Roles as the UI names them. The API sends them upper-case (`TRAINEE`). */
export type Role = 'Trainee' | 'Supervisor' | 'Evaluator';

export interface AuthUser {
  /** Server-issued pseudonym: the only identity the API returns. */
  displayName: string;
  role: Role;
  /** The login the user typed. Known only in the tab that signed in; the API does not return it. */
  email?: string;
}

/** A supervisor-approved reference revision, loaded by Capture from `GET /references`. */
export interface ApprovedReference {
  /** Server reference id. Selection is by id AND revision, never id alone. */
  id: string;
  revision: number;
  exerciseId: 'FORWARD_ARM_RAISE' | 'SHOULDER_ABDUCTION';
  name: string;
  version: string;
  source: string;
}
