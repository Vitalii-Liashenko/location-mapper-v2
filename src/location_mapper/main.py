import uvicorn
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from openai import APIConnectionError, InternalServerError, RateLimitError

from location_mapper.api import admin, health, matching
from location_mapper.api.errors import (
    llm_response_error_handler,
    openai_unavailable_handler,
    validation_error_handler,
)
from location_mapper.config import get_settings
from location_mapper.llm.chains import LlmResponseError

app = FastAPI(title="location-mapper")
app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
app.add_exception_handler(LlmResponseError, llm_response_error_handler)  # type: ignore[arg-type]
# APIConnectionError includes timeouts; InternalServerError is any 5xx answer
for unavailable in (APIConnectionError, RateLimitError, InternalServerError):
    app.add_exception_handler(unavailable, openai_unavailable_handler)  # type: ignore[arg-type]
app.include_router(matching.router)
app.include_router(admin.router)
app.include_router(health.router)


def run() -> None:
    settings = get_settings()
    # A relative path, like config.toml: the app is started from the project root
    command.upgrade(Config("alembic.ini"), "head")
    uvicorn.run(app, host=settings.app_host, port=settings.app_port)
