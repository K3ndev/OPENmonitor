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
`tools/opencode_status_adapter.py` should produce the normalized dict/JSON above.

Planned sources (priority):
1. **OpenCode local HTTP API (primary, user directive).**  
   - TODO: discover base URL, auth, endpoints, and response fields. Record findings here:
     - Base URL: `TBD`
     - Auth: `TBD`
     - Endpoint(s): `TBD`
     - Field mapping to `state/doing/model/session/message/ts`: `TBD`
2. **File fallback:** read from a local JSON file (e.g. `--from-file status.json`) for manual testing.
3. **Manual/simulated:** `tools/ble_sender_sim.py` can send arbitrary JSON for testing.

Mapping guidance (to refine):
- `state`: derive from API status (e.g. running/waiting/idle/error). If unknown, use `running` only when clearly active else `idle`/`waiting`.
- `doing`: current task/step/title from API; fallback to `message` or a short default.
- `model`: current model identifier/name from API.
