"""Tests for Zoom authentication module."""

import os
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from zoom_mcp.auth.zoom_auth import ZoomAuth
from zoom_mcp.zoom_api.errors import DEFAULT_ZOOM_API_BASE


def _mock_token_http(
    mock_client_class: MagicMock,
    access_token: str = "fake_access_token",
    *,
    api_url: str | None = None,
) -> None:
    """Configure mock so httpx.Client().post returns a successful OAuth response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    body: dict = {
        "access_token": access_token,
        "expires_in": 3600,
    }
    if api_url is not None:
        body["api_url"] = api_url
    mock_response.json.return_value = body
    mock_http = MagicMock()
    mock_http.post.return_value = mock_response
    mock_client_class.return_value.__enter__.return_value = mock_http
    mock_client_class.return_value.__exit__.return_value = None

@pytest.fixture
def zoom_auth():
    """Create a ZoomAuth instance for testing."""
    return ZoomAuth(
        api_key="test_api_key",
        api_secret="test_api_secret",
        account_id="test_account_id"
    )

def test_init(zoom_auth):
    """Test ZoomAuth initialization."""
    assert zoom_auth.api_key == "test_api_key"
    assert zoom_auth.api_secret == "test_api_secret"
    assert zoom_auth.account_id == "test_account_id"
    assert zoom_auth._token is None
    assert zoom_auth._token_expiry is None
    assert zoom_auth.api_base_url == DEFAULT_ZOOM_API_BASE

@patch("zoom_mcp.auth.zoom_auth.httpx.Client")
def test_get_access_token(mock_client_class, zoom_auth):
    """Test access token generation and retrieval."""
    _mock_token_http(mock_client_class)
    token = zoom_auth.get_access_token()
    assert token == "fake_access_token"
    mock_http = mock_client_class.return_value.__enter__.return_value
    mock_http.post.assert_called_once()
    call_kwargs = mock_http.post.call_args.kwargs
    assert call_kwargs["data"]["grant_type"] == "account_credentials"
    assert call_kwargs["data"]["account_id"] == "test_account_id"
    assert zoom_auth.api_base_url == DEFAULT_ZOOM_API_BASE

@patch("zoom_mcp.auth.zoom_auth.httpx.Client")
def test_api_base_url_from_token_api_url(mock_client_class, zoom_auth):
    """OAuth token may include api_url for cluster-specific REST host."""
    _mock_token_http(
        mock_client_class,
        api_url="https://faire.zoom.us/",
    )
    zoom_auth.get_access_token()
    assert zoom_auth.api_base_url == "https://faire.zoom.us"

@patch("zoom_mcp.auth.zoom_auth.httpx.Client")
def test_token_reuse(mock_client_class, zoom_auth):
    """Test that the same token is reused if still valid."""
    _mock_token_http(mock_client_class)
    token1 = zoom_auth.get_access_token()
    token2 = zoom_auth.get_access_token()
    assert token1 == token2
    mock_http = mock_client_class.return_value.__enter__.return_value
    assert mock_http.post.call_count == 1

@patch("zoom_mcp.auth.zoom_auth.httpx.Client")
def test_token_expiry(mock_client_class, zoom_auth):
    """Test that a new token is generated after expiry."""
    mock_response1 = MagicMock()
    mock_response1.status_code = 200
    mock_response1.json.return_value = {"access_token": "first_token", "expires_in": 3600}
    mock_response2 = MagicMock()
    mock_response2.status_code = 200
    mock_response2.json.return_value = {"access_token": "second_token", "expires_in": 3600}
    mock_http = MagicMock()
    mock_http.post.side_effect = [mock_response1, mock_response2]
    mock_client_class.return_value.__enter__.return_value = mock_http
    mock_client_class.return_value.__exit__.return_value = None

    token1 = zoom_auth.get_access_token()
    zoom_auth._token_expiry = datetime.now() - timedelta(hours=1)
    token2 = zoom_auth.get_access_token()
    assert token1 == "first_token"
    assert token2 == "second_token"
    assert mock_http.post.call_count == 2

def test_from_env():
    """Test creating ZoomAuth instance from environment variables."""
    # Set up test environment variables
    os.environ["ZOOM_API_KEY"] = "env_api_key"
    os.environ["ZOOM_API_SECRET"] = "env_api_secret"
    os.environ["ZOOM_ACCOUNT_ID"] = "env_account_id"
    
    try:
        auth = ZoomAuth.from_env()
        assert auth.api_key == "env_api_key"
        assert auth.api_secret == "env_api_secret"
        assert auth.account_id == "env_account_id"
    finally:
        # Clean up environment variables
        del os.environ["ZOOM_API_KEY"]
        del os.environ["ZOOM_API_SECRET"]
        del os.environ["ZOOM_ACCOUNT_ID"]

def test_from_env_missing_required():
    """Test that missing required environment variables raise ValueError."""
    # Remove required environment variables if they exist
    if "ZOOM_API_KEY" in os.environ:
        del os.environ["ZOOM_API_KEY"]
    if "ZOOM_API_SECRET" in os.environ:
        del os.environ["ZOOM_API_SECRET"]
    
    with pytest.raises(ValueError):
        ZoomAuth.from_env() 