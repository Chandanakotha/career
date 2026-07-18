"""Application exception handling.

The domain error itself still lives in ``app.services.resume_service`` (it is
named ``ResumeServiceError`` for historical reasons but is raised by every
module). It is re-exported here so new code can import it from a neutral place.
"""

from app.exceptions.handlers import register_exception_handlers

__all__ = ["register_exception_handlers"]
