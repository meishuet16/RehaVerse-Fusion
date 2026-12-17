"""P4 review routes. P1 registers the router only with a real backend adapter.

The default dependency fails closed. The canonical contracts package must be
available to the backend deployment when the router is constructed.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.errors import AppError
from app.core.responses import envelope
from app.review.domain import ReviewAuditEntry, ReviewProblem, parse_review_command
from app.review.service import ReviewBackend, ReviewReceiptRecord, ReviewService


def unavailable_review_backend() -> ReviewBackend:
    raise AppError("SERVICE_UNAVAILABLE", "Review service is unavailable.", 503)


def create_review_router(
    backend_dependency: Callable[..., ReviewBackend] = unavailable_review_backend,
) -> APIRouter:
    # Import at composition time. A missing canonical package prevents registration.
    from app.core.shared_contract import shared

    HistoryResponse = shared.HistoryResponse
    ReviewHistory = shared.ReviewHistory
    ReviewReceipt = shared.ReviewReceipt
    ReviewRequest = shared.ReviewRequest
    ReviewResponse = shared.ReviewResponse

    router = APIRouter(tags=["reviews"])

    def receipt(binding, record: ReviewReceiptRecord):
        plan = record.plan
        command = plan.command
        return ReviewReceipt(
            event_id=plan.event_id,
            binding=binding.model_dump(),
            revision=plan.sequence,
            created_at=plan.created_at,
            action=command.action,
            statement_id=command.statement_id,
            text=command.text,
            reason=command.reason,
            reviewer_pseudonym=record.reviewer_pseudonym,
            supersedes_id=command.supersedes_id,
        )

    def audit_receipt(binding, entry: ReviewAuditEntry):
        return ReviewReceipt(
            event_id=entry.event_id,
            binding=binding.model_dump(),
            revision=entry.sequence,
            created_at=entry.created_at,
            action=entry.action,
            statement_id=entry.statement_id,
            text=entry.text,
            reason=entry.reason,
            reviewer_pseudonym=entry.reviewer_pseudonym,
            supersedes_id=entry.supersedes_id,
        )

    @router.get("/sessions/{session_id}/reviews", response_model=HistoryResponse)
    def get_reviews(
        request: Request, session_id: str, backend: Annotated[ReviewBackend, Depends(backend_dependency)]
    ):
        result = ReviewService(backend).history(request, session_id)
        history = ReviewHistory(
            binding=result.binding.model_dump(),
            revision=result.revision,
            original_statements=[s.model_dump() for s in result.original_statements],
            events=[audit_receipt(result.binding, entry) for entry in result.audit],
        )
        return envelope(history)

    @router.post("/sessions/{session_id}/reviews", response_model=ReviewResponse)
    def post_review(
        request: Request,
        session_id: str,
        payload: ReviewRequest,
        backend: Annotated[ReviewBackend, Depends(backend_dependency)],
    ):
        try:
            command = parse_review_command(payload.model_dump())
        except ReviewProblem as problem:
            raise AppError("INVALID_DATA", "The review request contains invalid data.", 422) from problem
        result = ReviewService(backend).submit(request, session_id, command)
        return envelope(receipt(result.binding, result.record))

    return router
