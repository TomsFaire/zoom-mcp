# Phase 3 Design: Zoom Rooms Control Actions

**Date:** 2026-04-21
**Scope:** Write/control operations for Zoom Rooms fleet management
**Status:** Approved, ready for implementation

---

## 1. Goals

Enable an operator (human or agent) to recover a stuck or degraded Zoom Room by restarting the Zoom Rooms application or rebooting the underlying device hardware — safely, with meeting-in-progress protection by default.

This phase adds the first write operations to zoom-mcp. All existing tools remain read-only.

---

## 2. Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Control actions in scope | App restart + OS-level device reboot | Two distinct recovery levels; app restart first, reboot as escalation |
| Safety model | Check-then-act with `force` escape hatch | Refuse by default if meeting active; `force=True` overrides |
| Device targeting | Optional `device_id`; omit to target all devices in the room | Precision when needed, convenience when not |
| Code structure | New `rooms/control.py` + `tools/zoom_rooms_control.py` | Clean read/write separation; sets up Phase 5 governance split |

---

## 3. New Files

```
zoom_mcp/rooms/control.py              # RoomsControlService
zoom_mcp/tools/zoom_rooms_control.py   # Pydantic params + async handlers
tests/test_rooms_control_service.py    # Unit tests
scripts/test_zoom_rooms_control.py     # Smoke script for live verification
```

`server.py` gets ~10 new lines to import and register the two tools. No existing files change structurally.

---

## 4. Service Layer

### `RoomsControlService` (`zoom_mcp/rooms/control.py`)

Same constructor pattern as `RoomsService`: `__init__(self, auth: ZoomAuth)`, `_headers(token)`.

```python
async def restart_app(
    self,
    room_id: str,
    *,
    device_id: Optional[str] = None,
    force: bool = False,
) -> Dict[str, Any]: ...

async def reboot_device(
    self,
    room_id: str,
    *,
    device_id: Optional[str] = None,
    force: bool = False,
) -> Dict[str, Any]: ...
```

### Internal flow (both methods)

1. `GET /v2/rooms/{roomId}` — fetch room profile, extract `status`
2. If `status == "InMeeting"` and `force=False` → raise `ZoomMeetingActiveError` with room status details
3. Resolve devices:
   - `device_id` provided → use directly, `devices_targeted = [device_id]`
   - `device_id=None` → `GET /v2/rooms/{roomId}/devices`, collect all device IDs
4. For each device ID, call:
   - App restart: `PATCH /v2/rooms/{roomId}/devices/{deviceId}` body `{"action": "restart"}`
   - OS reboot: `PATCH /v2/rooms/{roomId}/devices/{deviceId}` body `{"action": "reboot"}`
5. Return `{room_id, action, forced, devices_targeted, results}` where `results` is a list of per-device outcomes: `[{device_id, success: bool, response: <Zoom API body or error message>}]`

### New exception

```python
class ZoomMeetingActiveError(ZoomAPIError):
    """Raised when a control action is blocked because a meeting is in progress."""
```

Added to `zoom_mcp/zoom_api/errors.py`.

### Zoom API endpoints

> **Verification required:** Exact endpoint path and accepted `action` values must be confirmed against the Zoom API docs for your account/license before implementation. The smoke script (`scripts/test_zoom_rooms_control.py`) will verify live behavior.

Expected endpoints based on Zoom Rooms API:
- `GET /v2/rooms/{roomId}` — room status (already used by `RoomsService`)
- `GET /v2/rooms/{roomId}/devices` — device list (already used by `RoomsService`)
- `PATCH /v2/rooms/{roomId}/devices/{deviceId}` — device control action

Required scope: **`room:write:admin`**

---

## 5. MCP Tools

### `restart_zoom_rooms_app`

```python
class RestartZoomRoomsAppParams(BaseModel):
    room_id: str = Field(..., description="Zoom Room ID")
    device_id: Optional[str] = Field(
        None,
        description="Specific device ID; omit to restart all devices in the room"
    )
    force: bool = Field(
        False,
        description="If true, restart even if a meeting is in progress"
    )
```

Docstring documents: purpose, `force` behaviour, required scope (`room:write:admin`).

### `reboot_zoom_room_device`

```python
class RebootZoomRoomDeviceParams(BaseModel):
    room_id: str = Field(..., description="Zoom Room ID")
    device_id: Optional[str] = Field(
        None,
        description="Specific device ID; omit to reboot all devices in the room"
    )
    force: bool = Field(
        False,
        description="If true, reboot even if a meeting is in progress"
    )
```

Both tools return a JSON string: `{room_id, action, forced, devices_targeted, results}` where `results` is `[{device_id, success, response}]`.

---

## 6. Tests

File: `tests/test_rooms_control_service.py`

| Test | Coverage |
|------|----------|
| `test_restart_app_success` | Happy path — room available, single device, PATCH called once with `action=restart` |
| `test_restart_app_all_devices` | No `device_id` — fetches device list, PATCH called once per device |
| `test_restart_app_blocks_active_meeting` | `status=InMeeting`, `force=False` → raises `ZoomMeetingActiveError` |
| `test_restart_app_force_overrides_meeting` | `status=InMeeting`, `force=True` → proceeds |
| `test_reboot_device_success` | Happy path — verifies action param is `"reboot"` not `"restart"` |
| `test_reboot_device_404` | Bad `room_id` → `ZoomNotFoundError` |
| `test_control_scope_error` | Zoom 400/4711 → `ZoomScopeError` |

Smoke script: `scripts/test_zoom_rooms_control.py` — verifies live auth + dry-runs the control endpoint against a non-production room.

---

## 7. Out of Scope (this phase)

- Meeting controls (mute participants, end meetings) — different scopes, Phase 3+ consideration
- Room settings updates (rename, location change) — lower operational priority
- Retry/backoff on 429 — existing behaviour (raise `ZoomRateLimitError`), unchanged
- Webhook-based proactive monitoring — Phase 4
- Audit logging — Phase 5
