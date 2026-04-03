"""Async HTTP client for Zoom Rooms REST endpoints."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from zoom_mcp.auth.zoom_auth import ZoomAuth
from zoom_mcp.zoom_api.errors import raise_for_zoom_response

logger = logging.getLogger(__name__)


class RoomsService:
    """Read-only Zoom Rooms calls (Phase 1). Requires ``room:read:admin`` (and related) scopes."""

    def __init__(self, auth: ZoomAuth) -> None:
        self._auth = auth

    def _headers(self, token: str) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def list_rooms(
        self,
        *,
        page_size: int = 30,
        next_page_token: Optional[str] = None,
        status: Optional[str] = None,
        room_type: Optional[str] = None,
        location_id: Optional[str] = None,
        unassigned_rooms: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """GET ``/v2/rooms`` — list Zoom Rooms in the account."""
        token = self._auth.get_access_token()
        url = f"{self._auth.api_base_url}/v2/rooms"
        params: Dict[str, Any] = {"page_size": page_size}
        if next_page_token:
            params["next_page_token"] = next_page_token
        if status is not None:
            params["status"] = status
        if room_type is not None:
            params["type"] = room_type
        if location_id is not None:
            params["location_id"] = location_id
        if unassigned_rooms is not None:
            params["unassigned_rooms"] = "true" if unassigned_rooms else "false"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._headers(token), params=params)
        raise_for_zoom_response(response, context="list zoom rooms")
        return response.json()

    async def get_room(self, room_id: str) -> Dict[str, Any]:
        """GET ``/v2/rooms/{roomId}`` — single Zoom Room."""
        token = self._auth.get_access_token()
        url = f"{self._auth.api_base_url}/v2/rooms/{room_id}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._headers(token))
        raise_for_zoom_response(response, context="get zoom room")
        return response.json()

    async def list_locations(
        self,
        *,
        page_size: int = 30,
        next_page_token: Optional[str] = None,
        parent_location_id: Optional[str] = None,
        location_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """GET ``/v2/rooms/locations`` — Zoom Room location hierarchy entries."""
        token = self._auth.get_access_token()
        url = f"{self._auth.api_base_url}/v2/rooms/locations"
        params: Dict[str, Any] = {"page_size": page_size}
        if next_page_token:
            params["next_page_token"] = next_page_token
        if parent_location_id is not None:
            params["parent_location_id"] = parent_location_id
        if location_type is not None:
            params["type"] = location_type

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._headers(token), params=params)
        raise_for_zoom_response(response, context="list zoom room locations")
        return response.json()

    async def list_room_devices(self, room_id: str) -> Dict[str, Any]:
        """GET ``/v2/rooms/{roomId}/devices`` — devices for a Zoom Room."""
        token = self._auth.get_access_token()
        url = f"{self._auth.api_base_url}/v2/rooms/{room_id}/devices"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._headers(token))
        raise_for_zoom_response(response, context="list zoom room devices")
        return response.json()
