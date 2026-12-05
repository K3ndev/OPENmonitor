# Protocol — BLE + Status JSON (PulseScreen)

## BLE
- **Device role:** ESP32 is BLE **peripheral (GATT server)**.
- **Advertised name:** `PulseScreen`
- **Service UUID:** `6E400001-B5A3-F393-E0A9-E50E24DCCA9E`
- **Characteristic UUID:** `6E400002-B5A3-F393-E0A9-E50E24DCCA9E`
  - Properties: **Write** + **Write Without Response**
  - Payload: UTF-8 JSON string (see below), sent in chunks of at most 20 bytes.
- The firmware accumulates chunks and tries to parse the buffer after each
  write, so a frame split across several ATT writes works as long as the JSON
  is complete before the next frame starts. Payloads are capped at 4 KiB.
- Keep `firmware/config.py`, this document, and the tools in sync if the UUIDs
  ever change.

## JSON status schema
Required fields:
- `state` (string): one of `waiting`, `idle`, `running`, `error`, `disconnected`
- `doing` (string): what the session/agent is currently doing (shown on screen)
- `model` (string): model name/id shown on screen

Optional fields:
- `session` (string): short session id
- `message` (string): short detail or error text
- `ts` (number|string): timestamp (epoch seconds preferred). Device shows it as “Last update”.

Example:
```json
{
  "state": "running",
  "doing": "shell: python3 tools/opencode_bridge.py",
  "model": "opencode/deepseek-v4.1-flash-free",
  "session": "dbdca2ec",
  "message": "thinking...",
  "ts": 1796471562
}
```

## Validation rules
- Unknown fields are ignored.
- If JSON is invalid: show state `error`, message `bad payload`.
- If required fields are missing: show state `error`, message `incomplete status`.
- Strings are truncated by the firmware (`doing`/`message` 256 chars,
  `model`/`session` 128) and again by the UI for display.

## Source of truth: OpenCode local HTTP API
The companion (`tools/opencode_bridge.py`) reads the live session from the
OpenCode local server and maps it to the schema above. BLE is only the
transport to the display.

### Connection + auth
- Read `~/.local/state/opencode/service.json`:
  ```json
  {"url": "http://127.0.0.1:49374", "password": "...", ...}
  ```
- Every request uses **HTTP Basic auth**: user `opencode`, password from the
  file. Example header:
  `Authorization: Basic base64("opencode:<password>")`.

### Endpoints used
| Purpose | Request | Shape |
| --- | --- | --- |
| Active sessions | `GET /api/session/active` | `{"data": {"<session id>": {"type": "running"\|"idle"\|...}}}` |
| Session detail | `GET /api/session/<id>` | `{"data": {id, title, model, outcome, time, ...}}` |
| Latest message | `GET /api/session/<id>/message?limit=1` | `{"data": [{type, content: [...], time: {...}}]}` |

### Field mapping
| PulseScreen | OpenCode source |
| --- | --- |
| `state` | active map `type`: `running`/`busy` → `running`; `idle` or `outcome=succeeded` → `idle`; `outcome=failed/error` → `error`; else `waiting` |
| `doing` | latest message activity: tool name + command/path/pattern, else `reasoning`/`text`, else session `title` |
| `model` | `session.model.providerID` + `/` + `session.model.id` |
| `session` | short suffix of session id (8 chars) |
| `message` | `thinking...` for fresh activity, else `last: <outcome>`, else `working`/`idle` |
| `ts` | `session.time.updated` (ms → s) |

The live status in `/api/session/active` wins over the last completed
`outcome`, so a running session is not shown as `error` just because the
previous turn failed.

### Adapter contract (host/tools)
`tools/opencode_status_adapter.py` normalizes arbitrary JSON into the schema.
Supported modes:
- `--from-file <path>`: read JSON from a file.
- `--json '<json>'`: read JSON from a string.
- `--cmd '<shell command>'`: run a command that prints JSON to stdout.
- `--api-base <url>`: reserved; the direct API path lives in
  `tools/opencode_bridge.py`.

Environment:
- `OPENCODE_STATUS_FILE`: fallback file when no mode is passed.

## Companion commands
```sh
# Print the mapped frame without touching BLE
python3 tools/opencode_bridge.py --dry-run --once

# List nearby PulseScreen devices
python3 tools/opencode_bridge.py --scan

# Run the live bridge (scan, then push on change)
python3 tools/opencode_bridge.py
```
