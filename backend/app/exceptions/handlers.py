"""Application-wide exception handlers.

Two jobs:

1. **One error shape.** Every failure leaves the API as
   ``{"detail": "...", "request_id": "..."}`` regardless of which layer raised it,
   so the frontend has a single thing to parse.
2. **Nothing fails silently.** Before these existed there were zero handlers
   registered, so any exception a route didn't explicitly catch became a bare 500
   with a traceback on stderr and no log record tying it to a request.

These are a safety net, not a replacement for the ``except ResumeServiceError``
blocks in the routes — those still run first and are unaffected. The net matters
for paths that never had handling, such as the dashboard routes.
"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger, request_id_var
from app.services.resume_service import ResumeServiceError
from app.services.storage import StorageError

logger = get_logger("app.errors")


def _request_id(request: Request) -> str:
    """The in-flight request's correlation id.

    Prefers the request scope over the contextvar: the catch-all 500 handler runs
    inside Starlette's ServerErrorMiddleware, which is *outside* our own
    middleware, so by then the contextvar has already been reset. The scope
    crosses that boundary intact.
    """
    return getattr(request.state, "request_id", "") or request_id_var.get()


def _body(detail: str, request: Request) -> dict[str, str]:
    payload = {"detail": detail}
    request_id = _request_id(request)
    if request_id:
        # Echoed so a user can quote it in a bug report and it can be grepped.
        payload["request_id"] = request_id
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ResumeServiceError)
    async def _domain_error(request: Request, exc: ResumeServiceError) -> JSONResponse:
        # An expected, user-facing outcome ("resume not found"), not a defect —
        # so it logs at INFO and carries no traceback. 5xx is different: that is
        # the service admitting fault, and it needs the stack.
        log = logger.error if exc.status_code >= 500 else logger.info
        log(
            "domain error",
            extra={
                "path": request.url.path,
                "status": exc.status_code,
                "detail": exc.detail,
            },
        )
        return JSONResponse(status_code=exc.status_code, content=_body(exc.detail, request))

    @app.exception_handler(StorageError)
    async def _storage_error(request: Request, exc: StorageError) -> JSONResponse:
        # StorageError carries no status code, unlike its sibling domain errors,
        # so anything reaching here is an unmapped storage failure — always ours.
        logger.exception("storage error", extra={"path": request.url.path})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_body("A storage error occurred. Please try again.", request),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI's default 422 body is a nested list the frontend has to walk.
        # Flatten it to "field: message" while keeping the raw errors under
        # "errors" for anyone who wants them.
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error.get("loc", ()) if part != "body")
            messages.append(f"{location}: {error.get('msg', 'invalid')}" if location else error.get("msg", "invalid"))
        logger.info(
            "request validation failed",
            extra={"path": request.url.path, "errors": len(messages)},
        )
        content = _body("; ".join(messages) or "Invalid request.", request)
        content["errors"] = exc.errors()
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=jsonable(content))

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Re-implements the default handler purely to attach request_id and keep
        # the response shape identical to every other error.
        if exc.status_code >= 500:
            logger.error(
                "http error",
                extra={"path": request.url.path, "status": exc.status_code},
            )
        return JSONResponse(
            status_code=exc.status_code,
            content=_body(str(exc.detail), request),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Last resort. Log everything, return nothing: the traceback may name
        # internal paths, SQL, or user data, so the client gets a request id to
        # quote and the detail stays in the logs.
        logger.exception(
            "unhandled exception",
            extra={"path": request.url.path, "method": request.method},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_body("An unexpected error occurred. Please try again.", request),
        )


def jsonable(value):
    """Coerces validation error payloads into JSON-safe data.

    Pydantic v2 errors can embed the offending input and a ``ctx`` holding the
    original exception object, neither of which json.dumps can serialise.
    """
    from fastapi.encoders import jsonable_encoder

    return jsonable_encoder(value)
