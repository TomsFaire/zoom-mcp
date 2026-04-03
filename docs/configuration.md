# Configuration and scopes

Single reference for **environment variables**, **Server-to-Server OAuth scopes**, and **running zoom-mcp in Cursor**.

Fleet roadmap: [zoom-rooms-roadmap.md](./zoom-rooms-roadmap.md).

---

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ZOOM_API_KEY` | Yes | Zoom S2S OAuth **Client ID** |
| `ZOOM_API_SECRET` | Yes | Zoom S2S OAuth **Client Secret** |
| `ZOOM_ACCOUNT_ID` | Yes | Zoom **Account ID** (used with `account_credentials` grant) |

Create a `.env` file in the **repository root** (same directory as `pyproject.toml`). The server calls `load_dotenv()` on startup so credentials are loaded when **current working directory** is the repo root.

Copy from `.env.example` and fill in real values. Do not commit `.env`.

---

## OAuth grant

This project uses **`grant_type=account_credentials`** with **`account_id`**, not `client_credentials`. Scopes are determined by the app configuration in the [Zoom Marketplace](https://marketplace.zoom.us/), not by a scope string on the token request.

---

## API base URL (`api_url`)

Zoom’s token response may include **`api_url`** (cluster-specific). `ZoomAuth` stores it and exposes **`api_base_url`** for REST calls. If absent, **`https://api.zoom.us`** is used.

---

## Scopes matrix (starter)

Exact scope strings depend on your Marketplace picker and account type. Add scopes on the **Server-to-Server OAuth** app, save, and re-activate the app if prompted. New scopes apply to **newly issued** tokens.

| Feature area | MCP / usage | Scopes to add (search in Marketplace) |
|--------------|-------------|----------------------------------------|
| User smoke test / `GET /users/me` | `scripts/test_zoom_connection.py` | `user:read:user` and/or `user:read:user:admin` |
| Account cloud recordings | `recordings://list`, `recording://…`, transcripts | Cloud recording read scopes for account recordings + transcript endpoints |
| Zoom Rooms (planned) | Phase 1+ roadmap | `room:read:admin`, then `room:write:admin` and granular room scopes as listed for each endpoint |

If Zoom returns **4711** (“does not contain scopes”), add the named scope(s), re-activate the app, and obtain a fresh token (restart MCP or wait for token refresh).

---

## Cursor MCP

1. Install the package in a venv at the repo: `pip install -e .` or `uv pip install -e .`.
2. In **Cursor → Settings → MCP**, add a server with **`cwd`** set to this repo so `.env` loads.

Example (adjust paths):

```json
{
  "mcpServers": {
    "zoom-mcp": {
      "command": "/absolute/path/to/zoom-mcp/.venv/bin/zoom-mcp",
      "cwd": "/absolute/path/to/zoom-mcp"
    }
  }
}
```

Alternative using the module:

```json
{
  "mcpServers": {
    "zoom-mcp": {
      "command": "/absolute/path/to/zoom-mcp/.venv/bin/python",
      "args": ["-m", "zoom_mcp.cli"],
      "cwd": "/absolute/path/to/zoom-mcp"
    }
  }
}
```

Reload MCP or restart Cursor. Confirm the server connects and tools/resources appear.

---

## Verifying Zoom API access (non-MCP)

From repo root:

```bash
python3 scripts/check_env.py
python3 scripts/test_zoom_connection.py
```
