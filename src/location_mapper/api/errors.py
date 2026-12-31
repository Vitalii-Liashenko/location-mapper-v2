import logging
from datetime import UTC, datetime
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import APIError

from location_mapper.llm.chains import LlmResponseError

logger = logging.getLogger(__name__)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Answers 400 with the same body for every invalid request, without validation details."""
    return _error_response(request, HTTPStatus.BAD_REQUEST)


async def llm_response_error_handler(request: Request, exc: LlmResponseError) -> JSONResponse:
    """Answers 502 when the model keeps giving invalid answers."""
    logger.error("%s: %s", request.url.path, exc)
    return _error_response(request, HTTPStatus.BAD_GATEWAY)


async def openai_unavailable_handler(request: Request, exc: APIError) -> JSONResponse:
    """Answers 503 when OpenAI (chat or embeddings) cannot be reached or refuses for now."""
    # Not the message: OpenAI puts account details into it
    logger.error(
        "%s: OpenAI is unavailable: %s, code=%s", request.url.path, type(exc).__name__, exc.code
    )
    return _error_response(request, HTTPStatus.SERVICE_UNAVAILABLE)


def _error_response(request: Request, status: HTTPStatus) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "timestamp": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "status": status.value,
            "error": status.phrase,
            "path": request.url.path,
        },
    )
