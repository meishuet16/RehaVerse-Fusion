import type {
  AnalysisView,
  ReviewHistory,
  ReviewReceipt,
  SessionListResponse,
  SessionResponse,
} from '../../../../../contracts/shared/v1/shared';
export function validateAnalysisV1(value: unknown): value is AnalysisView;
export function validateReviewHistoryV1(value: unknown): value is ReviewHistory;
export function validateReviewReceiptV1(value: unknown): value is ReviewReceipt;
export function validateSessionListResponseV1(value: unknown): value is SessionListResponse;
export function validateSessionResponseV1(value: unknown): value is SessionResponse;
