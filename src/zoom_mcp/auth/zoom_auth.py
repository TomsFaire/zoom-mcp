"""Zoom authentication module for MCP server.

This module handles Zoom OAuth 2.0 Server-to-Server authentication.
"""

import base64
import logging
import os
from datetime import datetime, timedelta
from typing import Optional

import httpx

from zoom_mcp.zoom_api.errors import DEFAULT_ZOOM_API_BASE

logger = logging.getLogger(__name__)


class ZoomAuth:
    """Handles Zoom OAuth 2.0 Server-to-Server authentication."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        account_id: Optional[str] = None
    ):
        """Initialize Zoom authentication.

        Args:
            api_key: Zoom Client ID (same value as ``ZOOM_API_KEY`` in env).
            api_secret: Zoom Client Secret (same value as ``ZOOM_API_SECRET`` in env).
            account_id: Zoom Account ID (required for ``account_credentials`` grant).
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.account_id = account_id
        self._token = None
        self._token_expiry = None
        self._api_base_url: Optional[str] = None

    def get_access_token(self) -> str:
        """Get a valid access token, generating a new one if necessary.

        Returns:
            str: The access token
        """
        if self._is_token_valid():
            return self._token

        return self._generate_token()

    @property
    def api_base_url(self) -> str:
        """Base URL for Zoom REST API calls (from token ``api_url`` or default)."""
        if self._api_base_url:
            return self._api_base_url
        return DEFAULT_ZOOM_API_BASE

    def _is_token_valid(self) -> bool:
        """Check if the current token is still valid.

        Returns:
            bool: True if token is valid, False otherwise
        """
        if not self._token or not self._token_expiry:
            return False
        # Add 5 minute buffer before expiry
        return datetime.now() < (self._token_expiry - timedelta(minutes=5))

    def _generate_token(self) -> str:
        """Generate a new access token using OAuth2.

        Returns:
            str: The access token

        Raises:
            Exception: If token generation fails
        """
        if not self.account_id:
            raise ValueError(
                "account_id is required for Zoom Server-to-Server OAuth "
                "(grant_type=account_credentials)"
            )

        # Create base64 encoded credentials
        credentials = base64.b64encode(
            f"{self.api_key}:{self.api_secret}".encode()
        ).decode()

        logger.debug(
            "Requesting Zoom OAuth token (account_credentials) for account_id=%s",
            self.account_id,
        )

        # Server-to-Server OAuth uses account_credentials, not client_credentials.
        # Scopes come from the app configuration in the Zoom Marketplace, not this request.
        with httpx.Client() as client:
            response = client.post(
                "https://zoom.us/oauth/token",
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Host": "zoom.us",
                },
                data={
                    "grant_type": "account_credentials",
                    "account_id": self.account_id,
                },
                timeout=10.0,
            )

            logger.debug("Zoom OAuth token response status: %s", response.status_code)
            
            if response.status_code != 200:
                error_message = f"Failed to get OAuth token: {response.status_code} - {response.text}"
                raise Exception(error_message)
                
            data = response.json()

        # Store token and expiry
        self._token = data["access_token"]
        self._token_expiry = datetime.now() + timedelta(seconds=data["expires_in"])
        api_url = data.get("api_url")
        if isinstance(api_url, str) and api_url.strip():
            self._api_base_url = api_url.rstrip("/")
        else:
            self._api_base_url = None

        return self._token

    @classmethod
    def from_env(cls) -> "ZoomAuth":
        """Create a ZoomAuth instance from environment variables.

        Returns:
            ZoomAuth: Configured ZoomAuth instance

        Raises:
            ValueError: If required environment variables are not set
        """
        api_key = os.getenv("ZOOM_API_KEY")
        api_secret = os.getenv("ZOOM_API_SECRET")
        account_id = os.getenv("ZOOM_ACCOUNT_ID")

        if not api_key or not api_secret:
            raise ValueError(
                "ZOOM_API_KEY and ZOOM_API_SECRET environment variables must be set"
            )
            
        if not account_id:
            raise ValueError(
                "ZOOM_ACCOUNT_ID environment variable must be set"
            )

        return cls(api_key=api_key, api_secret=api_secret, account_id=account_id) 