from datetime import UTC, datetime

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Той самий формат, що й у Java-версії (див. tests/evaluation/baseline.json)."""
    return JSONResponse(
        status_code=400,
        content={
            "timestamp": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "status": 400,
            "error": "Bad Request",
            "path": request.url.path,
        },
    )
