/** Roles as the UI names them. The API sends them upper-case (`TRAINEE`). */
export type Role = 'Trainee' | 'Supervisor' | 'Evaluator';

export interface AuthUser {
  /** Server-issued pseudonym: the only identity the API returns. */
  displayName: string;
  role: Role;
  /** The login the user typed. Known only in the tab that signed in; the API does not return it. */
  email?: string;
  /**
   * References offered on Capture. The auth API does not return these, so a real
   * sign-in leaves it empty until Capture loads them from the references API.
   */
  approvedReferences?: readonly ApprovedReference[];
}

/** A supervisor-approved reference movement offered on the Capture page. */
export interface ApprovedReference {
  id: string;
  exerciseId: 'FORWARD_ARM_RAISE' | 'SHOULDER_ABDUCTION';
  name: string;
  version: string;
  source: string;
}
