"""Contact status taxonomy (Stage 11)."""

from __future__ import annotations

STATUSES: list[str] = ["Not Mailed", "Mailed", "Failed", "Invalid Email"]
VALID_STATUSES = set(STATUSES)
DEFAULT_STATUS = "Not Mailed"


def is_valid_status(status: str) -> bool:
    return status in VALID_STATUSES
