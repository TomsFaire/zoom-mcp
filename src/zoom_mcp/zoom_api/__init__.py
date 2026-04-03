"""Shared Zoom REST API helpers (errors, future HTTP client patterns)."""

from zoom_mcp.zoom_api.errors import (
    ZoomAPIError,
    ZoomAuthError,
    ZoomNotFoundError,
    ZoomRateLimitError,
    ZoomScopeError,
    raise_for_zoom_response,
)

__all__ = [
    "ZoomAPIError",
    "ZoomAuthError",
    "ZoomNotFoundError",
    "ZoomRateLimitError",
    "ZoomScopeError",
    "raise_for_zoom_response",
]
