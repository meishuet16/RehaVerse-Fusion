"""Success envelope: ``{"data": ..., "request_id": ...}``."""

from __future__ import annotations

from pydantic import BaseModel

from app.core.logging import request_id_var


class Envelope[T](BaseModel):
    data: T
    request_id: str | None


def envelope[T](data: T) -> Envelope[T]:
    return Envelope[T](data=data, request_id=request_id_var.get())
