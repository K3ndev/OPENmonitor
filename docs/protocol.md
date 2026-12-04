# Protocol — BLE + Status JSON (PulseScreen)

## BLE (draft)
- **Device role:** ESP32 is BLE **peripheral (GATT server)**.
- **Advertised name (draft):** `PulseScreen`
- **Service UUID (draft):** `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` (placeholder, to be finalized)
- **Characteristic UUID (draft):** `6E400002-B5A3-F393-E0A9-E50E24DCCA9E` (placeholder, write)
  - Properties: **Write** and/or **Write Without Response**
  - Payload: UTF-8 JSON string (see below)

> Final UUIDs must be documented here before release; update `firmware/config.py` and tools accordingly.

## JSON status schema (draft)
Required fields:
- `state` (string): one of `waiting`, `idle`, `running`, `error`, `disconnected` (device may also show `disconnected` on BLE loss)
- `doing` (string): what the session/agent is currently doing (shown on screen)
- `model` (string): model name/id shown on screen

Optional fields:
- `session` (string): session name or id
- `message` (string): short detail or error text
- `ts` (number|string): timestamp (epoch seconds preferred). Device may show as “Last update”.

Example:
```json
{
  "state": "running",
  "doing": "Editing firmware/ble/ble_service.py",
  "model": "gpt-4.1",
  "session": "sess_abc123",
  "message": "",
  "ts": 1730000000
}
```

## Validation rules
- Unknown fields are ignored.
- If JSON is invalid: show state `error`, message like `bad payload`.
- If required fields missing: show state `error`, message like `incomplete status` (or list missing keys in logs).
- Truncate very long strings for display (limits defined in firmware config/UI).

## Adapter contract (host/tools)
`tools/opencode_status_adapter.py` produces normalized JSON for PulseScreen.

Current supported modes (implemented):
- `--from-file <path>`: read JSON from a file.
- `--json '<json>'`: read JSON from a string.
- `--cmd '<shell command>'`: run a command that prints JSON to stdout (useful to wrap `opencode api ...` or custom scripts).
- `--api-base <url>`: reserved (not implemented yet). Use `--cmd`/`--from-file` until endpoints are finalized.

Environment:
- `OPENCODE_STATUS_FILE`: if set and no mode is passed, adapter will try to read from this file.

### OpenCode local HTTP API (primary goal)
User directive: prefer OpenCode **local HTTP API**. In this environment, a local server process was observed (e.g. listening on `127.0.0.1:49374` in some runs), but direct unauthenticated HTTP probes may return the web UI/unauthorized responses depending on version/config. Practical approach:
- Use `opencode api ...` CLI (or inspect OpenCode docs for your version) to retrieve session/status data, then pipe/convert to normalized JSON.
- Or run a small script that calls the correct authenticated endpoint and prints normalized JSON, then use `--cmd`.

**TODO (fill in once confirmed):**
- Base URL: `TBD` (example seen historically: `http://127.0.0.1:<port>`)
- Auth: `TBD` (headers/token if required)
- Endpoint(s) for “current session status”: `TBD`
- Field mapping to `state/doing/model/session/message/ts`: `TBD`

Mapping guidance (to refine):
- `state`: map running/busy → `running`, idle/done → `idle`, errors → `error`, otherwise → `waiting`.
- `doing`: current task/title/activity from API; fallback to message or `"Unknown"`.
- `model`: active model name/id from API/session.
