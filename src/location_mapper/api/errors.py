from datetime import UTC, datetime

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Answers 400 with the same body for every invalid request, without validation details."""
    return JSONResponse(
        status_code=400,
        content={
            "timestamp": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "status": 400,
            "error": "Bad Request",
            "path": request.url.path,
        },
    )
