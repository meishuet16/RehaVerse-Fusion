import type { AnalysisView, ReviewHistory, SessionResponse } from '../../../../../contracts/shared/v1/shared';
export function validateAnalysisV1(value: unknown): value is AnalysisView;
export function validateReviewHistoryV1(value: unknown): value is ReviewHistory;
export function validateSessionResponseV1(value: unknown): value is SessionResponse;
