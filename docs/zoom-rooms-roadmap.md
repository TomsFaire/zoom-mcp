# Zoom Rooms fleet roadmap

This document extends the **zoom-mcp** Server-to-Server OAuth foundation toward **Zoom Rooms fleet management**: inventory, observability, permitted control actions, and proactive monitoring.

For environment variables, scopes, and Cursor setup, see [configuration.md](./configuration.md).

---

## 1. Goals and principles

**Product goal:** Use MCP as the **operator interface** for a Zoom Rooms fleet: discover rooms/devices, assess health, act where Zoom allows, and surface anomalies—safely for humans or agents.

**Principles**

- **Read before write:** Inventory and observability before control-plane actions.
- **Thin MCP, thick domain layer:** Keep HTTP + Zoom specifics in internal modules; expose **narrow tools** on top.
- **Explicit scope boundaries:** Each tool documents **required Zoom scopes**; failures return **actionable** messages (e.g. scope error `4711`, rate limits).
- **Idempotent, auditable actions:** Control tools support dry-run or confirmation where destructive; structured logs for **who/what/when**.
- **Monitoring split:** **Polling** fits MCP jobs; **continuous alerting** usually needs a **separate webhook/scheduler**—MCP focuses on investigate and remediate unless a long-running worker is added deliberately.

---

## 2. Current foundation

- **Auth:** Server-to-Server OAuth (`account_credentials`) with `ZOOM_API_KEY`, `ZOOM_API_SECRET`, `ZOOM_ACCOUNT_ID`; token caching in `ZoomAuth`.
- **Transport:** FastMCP (stdio); `load_dotenv()` on startup.
- **Surface today:** Cloud recordings (list/get) and `get_recording_transcript`.

**Gaps addressed in Phase 0:** Shared Zoom REST error handling, optional **`api_url`** from token for API base URL, documentation for config and scopes.

**Remaining gaps for fleet:** Rooms HTTP client/service, Rooms tools, webhook ingestion (optional service), operational runbooks.

---

## 3. Capability map (features → Zoom surfaces)

Verify exact routes and scopes in current [Zoom Rooms APIs](https://developers.zoom.us/docs/api/rooms/) and your account/license.

| Capability | Operator intent | Typical Zoom side | Notes |
|------------|-----------------|-------------------|--------|
| **Inventory** | List rooms, locations | List rooms, locations | Foundation |
| **Device detail** | Per-room devices, versions | Device / signage endpoints as applicable | For “who is out of date?” |
| **Health / status** | Online/offline, issues | Status, alerts, events | Polling + events |
| **Software / updates** | Push or trigger upgrades | Often ZDM / admin flows | Not always one REST “set version” |
| **Restart / control** | Recover stuck room | Client restart vs OS reboot often **asymmetric** | Confirm per device class |
| **Monitoring** | Proactive detection | Webhooks + polls | Webhooks need public HTTPS |
| **Reporting** | Fleet rollups | Your jobs aggregating API data | MCP can expose snapshot tools |

---

## 4. Architecture (target)

```mermaid
flowchart LR
  subgraph cursor [Cursor / Agent]
    A[User or agent]
  end
  subgraph mcp [zoom-mcp process]
    T[FastMCP tools]
    S[Domain services: Rooms / Recordings]
    Z[ZoomAuth + HTTP helpers]
  end
  subgraph zoom [Zoom]
    API[REST APIs]
    WH[Webhooks optional]
  end
  A --> T
  T --> S
  S --> Z
  Z --> API
  WH -.-> Mon[Monitor service optional]
```

- **`ZoomAuth`:** Token + optional **`api_url`** → API base for REST calls.
- **HTTP layer:** Shared client patterns (timeouts, 429 backoff, pagination helpers—incremental).
- **Domain services:** e.g. `RoomsService` separate from recordings.
- **MCP layer:** Tools call services only.

---

## 5. Phased roadmap

### Phase 0 — Foundation (current)

- Documentation: [configuration.md](./configuration.md) (env, scopes matrix starter, Cursor).
- **Structured Zoom API errors** (`zoom_mcp.zoom_api.errors`): scope, auth, not found, rate limit, generic.
- **`api_url` from token** stored on `ZoomAuth`; recordings use **`api_base_url`** for REST paths.
- **Tests:** Error classification + auth `api_url` (mocked HTTP).

### Phase 1 — Read-only inventory

- Tools: `list_zoom_rooms`, `get_zoom_room`, locations/devices as APIs allow.
- Scopes: **`room:read:admin`** (+ granular read scopes per Marketplace).

### Phase 2 — Observability

- Status, versions, alerts/events where exposed; optional fleet summary tool (capped pagination).

### Phase 3 — Actions

- Documented controls only (e.g. restart client); safety flags; write scopes.

### Phase 4 — Proactive monitoring

- Webhook receiver (separate deployable); optional MCP tools reading recent events.

### Phase 5 — Governance

- Optional split read vs write S2S apps; audit log of MCP actions; runbooks aligned with tool names.

---

## 6. MCP conventions (target)

- **Naming:** `zoom_rooms_*` vs `zoom_recordings_*`.
- **Outputs:** Stable JSON (Pydantic) + short summary for agents.
- **Resources vs tools:** Prefer tools for parameterized queries; resources optional for stable URIs.

---

## 7. Testing and risks

- **Unit:** Mock `httpx` for services; error parser unit tests.
- **Integration:** Scripts mirroring `scripts/test_zoom_connection.py` per domain.
- **Risks:** API/licensing variance (ZDM), rate limits, MCP timeouts on huge fleets—use pagination caps and later “job + poll” if needed.

---

## 8. Milestone order

1. Phase 0 (this doc + code in repo).
2. Phase 1: list/get rooms (+ devices if required).
3. Phase 2: status/version snapshot.
