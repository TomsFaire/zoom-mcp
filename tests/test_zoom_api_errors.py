"""Tests for Zoom REST error classification."""

import httpx
import pytest

from zoom_mcp.zoom_api.errors import (
    ZoomAPIError,
    ZoomAuthError,
    ZoomNotFoundError,
    ZoomRateLimitError,
    ZoomScopeError,
    raise_for_zoom_response,
)


def _make_response(
    status_code: int,
    *,
    json_body=None,
    text: str = "",
    headers: dict | None = None,
) -> httpx.Response:
    request = httpx.Request("GET", "https://api.zoom.us/v2/test")
    if json_body is not None:
        return httpx.Response(
            status_code,
            request=request,
            json=json_body,
            headers=headers or {},
        )
    return httpx.Response(
        status_code,
        request=request,
        content=text.encode("utf-8") if text else b"{}",
        headers=headers or {},
    )


def test_raise_for_zoom_response_success_noop():
    response = _make_response(200, json_body={"meetings": []})
    raise_for_zoom_response(response)


def test_raise_for_zoom_scope_error_code_4711():
    response = _make_response(
        400,
        json_body={"code": 4711, "message": "Invalid access token, does not contain scopes:[x]."},
    )
    with pytest.raises(ZoomScopeError) as exc_info:
        raise_for_zoom_response(response, context="list rooms")
    assert "list rooms" in str(exc_info.value)
    assert exc_info.value.zoom_code == 4711


def test_raise_for_zoom_scope_error_message_heuristic():
    response = _make_response(
        400,
        json_body={"message": "Does not contain scopes for this operation"},
    )
    with pytest.raises(ZoomScopeError):
        raise_for_zoom_response(response)


def test_raise_for_zoom_auth_error():
    response = _make_response(401, json_body={"message": "Invalid access token"})
    with pytest.raises(ZoomAuthError):
        raise_for_zoom_response(response)


def test_raise_for_zoom_not_found():
    response = _make_response(404, json_body={"code": 1001, "message": "Not found"})
    with pytest.raises(ZoomNotFoundError):
        raise_for_zoom_response(response)


def test_raise_for_zoom_rate_limit():
    response = _make_response(
        429,
        json_body={"message": "Too many requests"},
        headers={"Retry-After": "60"},
    )
    with pytest.raises(ZoomRateLimitError) as exc_info:
        raise_for_zoom_response(response)
    assert exc_info.value.retry_after == "60"


def test_raise_for_zoom_generic_api_error():
    response = _make_response(500, json_body={"message": "Internal error"})
    with pytest.raises(ZoomAPIError) as exc_info:
        raise_for_zoom_response(response)
    assert exc_info.value.status_code == 500
    assert not isinstance(exc_info.value, ZoomScopeError)
