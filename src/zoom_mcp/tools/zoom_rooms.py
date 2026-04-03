"""MCP tool parameters and handlers for Zoom Rooms (read-only inventory)."""

from __future__ import annotations

import json
from typing import Optional

from pydantic import BaseModel, Field

from zoom_mcp.auth.zoom_auth import ZoomAuth
from zoom_mcp.rooms.service import RoomsService


class ZoomRoomsListParams(BaseModel):
    """Query parameters for listing Zoom Rooms (``GET /v2/rooms``)."""

    page_size: int = Field(30, ge=1, le=300, description="Page size (max 300)")
    next_page_token: Optional[str] = Field(None, description="Pagination token from prior response")
    status: Optional[str] = Field(
        None,
        description="Filter: Offline, Available, InMeeting, UnderConstruction",
    )
    room_type: Optional[str] = Field(
        None,
        description="Maps to Zoom query param type: ZoomRoom, SchedulingDisplayOnly, DigitalSignageOnly",
    )
    location_id: Optional[str] = Field(None, description="Parent location ID filter")
    unassigned_rooms: Optional[bool] = Field(None, description="If true, only unassigned rooms")


class ZoomRoomGetParams(BaseModel):
    """Path parameter for a single Zoom Room."""

    room_id: str = Field(..., description="Zoom Room ID from list_zoom_rooms")


class ZoomRoomLocationsListParams(BaseModel):
    """Query parameters for ``GET /v2/rooms/locations``."""

    page_size: int = Field(30, ge=1, le=300)
    next_page_token: Optional[str] = None
    parent_location_id: Optional[str] = None
    location_type: Optional[str] = Field(
        None,
        description="Maps to Zoom query param type: country, states, city, campus, building, floor",
    )


class ZoomRoomDevicesListParams(BaseModel):
    """List devices for one Zoom Room."""

    room_id: str = Field(..., description="Zoom Room ID from list_zoom_rooms")


async def zoom_rooms_list(auth: ZoomAuth, params: ZoomRoomsListParams) -> str:
    service = RoomsService(auth)
    data = await service.list_rooms(
        page_size=params.page_size,
        next_page_token=params.next_page_token,
        status=params.status,
        room_type=params.room_type,
        location_id=params.location_id,
        unassigned_rooms=params.unassigned_rooms,
    )
    return json.dumps(data)


async def zoom_room_get(auth: ZoomAuth, params: ZoomRoomGetParams) -> str:
    service = RoomsService(auth)
    data = await service.get_room(params.room_id)
    return json.dumps(data)


async def zoom_room_locations_list(
    auth: ZoomAuth, params: ZoomRoomLocationsListParams
) -> str:
    service = RoomsService(auth)
    data = await service.list_locations(
        page_size=params.page_size,
        next_page_token=params.next_page_token,
        parent_location_id=params.parent_location_id,
        location_type=params.location_type,
    )
    return json.dumps(data)


async def zoom_room_devices_list(
    auth: ZoomAuth, params: ZoomRoomDevicesListParams
) -> str:
    service = RoomsService(auth)
    data = await service.list_room_devices(params.room_id)
    return json.dumps(data)
