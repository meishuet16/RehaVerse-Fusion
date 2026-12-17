import type { ExerciseId } from '../types/contracts';
import { apiGet } from './apiClient';
import type { ReferenceView } from './sharedContract';

/** One approved (or visible) reference revision, as listed by `GET /references`. */
export interface ReferenceSummary {
  reference_id: string;
  revision: number;
  exercise_id: ExerciseId;
  approval_status: string;
  name: string;
  provenance: string;
  source: string;
  quality_config_version: string;
  approved_at: string | null;
}

/** Compatible references for one exercise. Trainees only receive approved revisions. */
export function fetchReferences(exerciseId: ExerciseId, signal?: AbortSignal): Promise<ReferenceSummary[]> {
  return apiGet<ReferenceSummary[]>(`/references?exercise_id=${encodeURIComponent(exerciseId)}`, { signal });
}

export function fetchReferenceRevision(
  referenceId: string,
  revision: number,
  signal?: AbortSignal,
): Promise<ReferenceView> {
  return apiGet<ReferenceView>(`/references/${encodeURIComponent(referenceId)}/revisions/${revision}`, {
    signal,
  });
}
