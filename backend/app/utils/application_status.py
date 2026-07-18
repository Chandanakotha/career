"""Application status taxonomy (Stage 10).

Single source of truth for the allowed statuses, the coarse filter/summary groups
they roll up into, and which statuses count as a recruiter "response".
"""

from __future__ import annotations

# The full ordered list of allowed statuses.
STATUSES: list[str] = [
    "Applied",
    "Application Submitted",
    "Waiting",
    "HR Contacted",
    "Assessment Received",
    "Assessment Completed",
    "Technical Interview",
    "Manager Interview",
    "HR Interview",
    "Final Interview",
    "Offer Received",
    "Selected",
    "Rejected",
    "Withdrawn",
    "On Hold",
]
VALID_STATUSES = set(STATUSES)
DEFAULT_STATUS = "Applied"

# Coarse groups used by both the filter panel and the summary cards.
STATUS_GROUPS: dict[str, list[str]] = {
    "Applied": ["Applied", "Application Submitted"],
    "Waiting": ["Waiting", "HR Contacted"],
    "Assessment": ["Assessment Received", "Assessment Completed"],
    "Interview": ["Technical Interview", "Manager Interview", "HR Interview", "Final Interview"],
    "Offer": ["Offer Received"],
    "Selected": ["Selected"],
    "Rejected": ["Rejected"],
    "Withdrawn": ["Withdrawn"],
    "On Hold": ["On Hold"],
}

# A "response" = any progression beyond the initial applied/waiting states
# (interviews, assessments, offers, selection and even rejections count).
_NON_RESPONSE = {"Applied", "Application Submitted", "Waiting", "Withdrawn", "On Hold"}
RESPONSE_STATUSES = [s for s in STATUSES if s not in _NON_RESPONSE]


def is_valid_status(status: str) -> bool:
    return status in VALID_STATUSES


def statuses_for_group(group: str) -> list[str] | None:
    """Return the statuses for a filter group, or None for 'All'/unknown."""
    if not group or group.lower() == "all":
        return None
    return STATUS_GROUPS.get(group)
