"""Analytics module (Stage 14).

A read-only insights layer built entirely on top of the data the other modules
already own (ATS score reports, JD matches, applications, cold-email logs). It
performs **no** business logic of its own — every figure is an aggregate over
existing rows, scoped by ``user_id`` so a user only ever sees their own analytics.

Public surface:

  * :class:`~app.services.analytics.analytics_service.AnalyticsService`
    — the single entry point behind the ``/api/analytics`` endpoints.
"""

from app.services.analytics.analytics_service import AnalyticsService

__all__ = ["AnalyticsService"]
