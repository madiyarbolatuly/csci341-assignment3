"""Small helpers shared by the routers."""

from __future__ import annotations

from pydantic import BaseModel

from ..errors import bad_request


def reject_nulls(payload: BaseModel, required: tuple[str, ...]) -> None:
    """In PATCH bodies an explicit null is only allowed for optional columns."""
    for name in required:
        if name in payload.model_fields_set and getattr(payload, name) is None:
            raise bad_request(f"{name} cannot be null.")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def normalize_phone(phone: str) -> str:
    """Drop spaces, dashes and brackets; the CHECK constraint validates the rest."""
    return "".join(ch for ch in phone if ch not in " -()")
