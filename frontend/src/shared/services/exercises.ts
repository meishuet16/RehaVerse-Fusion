import type { ExerciseSummary } from '../types/contracts';
import { apiGet } from './apiClient';

/** Supported exercise categories. Owner: P1 (reference APIs). */
export function fetchExercises(signal?: AbortSignal): Promise<ExerciseSummary[]> {
  return apiGet<ExerciseSummary[]>('/exercises', { signal });
}
