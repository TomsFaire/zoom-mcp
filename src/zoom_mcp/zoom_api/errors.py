"""Map Zoom REST responses to structured errors for tools and services."""

from __future__ import annotations

from typing import Optional

import httpx

DEFAULT_ZOOM_API_BASE = "https://api.zoom.us"


class ZoomAPIError(Exception):
    """Zoom REST API returned a non-success status."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        zoom_code: Optional[int] = None,
        raw_body: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.zoom_code = zoom_code
        self.raw_body = raw_body


class ZoomScopeError(ZoomAPIError):
    """Token is missing a required scope (often HTTP 400, Zoom code 4711)."""


class ZoomAuthError(ZoomAPIError):
    """Invalid or expired bearer token (HTTP 401)."""


class ZoomNotFoundError(ZoomAPIError):
    """Resource not found (HTTP 404)."""


class ZoomRateLimitError(ZoomAPIError):
    """Rate limited (HTTP 429)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 429,
        zoom_code: Optional[int] = None,
        raw_body: Optional[str] = None,
        retry_after: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            zoom_code=zoom_code,
            raw_body=raw_body,
        )
        self.retry_after = retry_after


def _parse_zoom_error_payload(response: httpx.Response) -> tuple[Optional[int], Optional[str], str]:
    """Extract Zoom ``code`` and human message from JSON body when present."""
    raw = response.text
    try:
        data = response.json()
    except Exception:
        return None, None, raw

    if not isinstance(data, dict):
        return None, None, raw

    code = data.get("code")
    zoom_code: Optional[int]
    if isinstance(code, int):
        zoom_code = code
    elif code is not None:
        try:
            zoom_code = int(code)
        except (TypeError, ValueError):
            zoom_code = None
    else:
        zoom_code = None

    message = data.get("message") or data.get("reason") or data.get("error")
    if message is not None:
        message = str(message)
    return zoom_code, message, raw


def raise_for_zoom_response(
    response: httpx.Response,
    *,
    context: str = "",
) -> None:
    """Raise a specific :class:`ZoomAPIError` if ``response`` is not successful.

    Args:
        response: Completed ``httpx`` response (sync or async client).
        context: Short label prepended to the message (e.g. ``"list recordings"``).

    Raises:
        ZoomScopeError: Missing OAuth scope for the operation.
        ZoomAuthError: Unauthorized.
        ZoomNotFoundError: Not found.
        ZoomRateLimitError: Too many requests.
        ZoomAPIError: Other error responses.
    """
    if response.is_success:
        return

    zoom_code, zoom_message, raw = _parse_zoom_error_payload(response)
    status = response.status_code
    prefix = f"{context}: " if context else ""
    base_msg = zoom_message or raw or f"HTTP {status}"

    if status == 429:
        retry_after = response.headers.get("Retry-After")
        raise ZoomRateLimitError(
            f"{prefix}{base_msg}",
            status_code=status,
            zoom_code=zoom_code,
            raw_body=raw,
            retry_after=retry_after,
        )

    if status == 404:
        raise ZoomNotFoundError(
            f"{prefix}{base_msg}",
            status_code=status,
            zoom_code=zoom_code,
            raw_body=raw,
        )

    if status == 401:
        raise ZoomAuthError(
            f"{prefix}{base_msg}",
            status_code=status,
            zoom_code=zoom_code,
            raw_body=raw,
        )

    if zoom_code == 4711 or (
        zoom_message and "does not contain scopes" in zoom_message.lower()
    ):
        raise ZoomScopeError(
            f"{prefix}{base_msg}",
            status_code=status,
            zoom_code=zoom_code,
            raw_body=raw,
        )

    raise ZoomAPIError(
        f"{prefix}{base_msg}",
        status_code=status,
        zoom_code=zoom_code,
        raw_body=raw,
    )
