import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader

from location_mapper.config import Settings, get_settings

API_KEY_HEADER = "X-Admin-Api-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def require_admin(
    settings: Annotated[Settings, Depends(get_settings)],
    api_key: Annotated[str | None, Security(api_key_header)],
) -> None:
    expected = settings.admin_api_key.get_secret_value() if settings.admin_api_key else ""
    if not expected:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Admin endpoints are disabled: ADMIN_API_KEY is not set"
        )
    # Порівняння за сталий час; bytes, бо compare_digest не приймає не-ASCII рядки
    if api_key is None or not secrets.compare_digest(api_key.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing admin API key")
