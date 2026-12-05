# UI Design — PulseScreen (strict)

## Hard rules
- **NO dark blue themes.** Do not use dark navy/indigo/slate-blue as background
  or theme base. Allowed accents: green, amber, red, teal (not dark blue),
  charcoal, orange. Light/warm neutral backgrounds (off-white, light gray) with
  near-black/dark gray text.
- **NO rounded corners.** All panels, bars, indicators and dividers are sharp
  rectangles. Straight lines only.

## Screen layout (320×240, landscape)
- **Top bar (30 px):** 4 px state-accent stripe, `PulseScreen` label, and a
  three-block BLE indicator (green when connected, gray outline otherwise).
- **Main area:**
  - Large **STATE** text (2× scaled 8×8 font: `WAITING`, `RUNNING`, `IDLE`,
    `ERROR`)
  - `DOING` label + value (latest tool/command/thinking)
  - `MODEL` label + value
  - `SESSION` label + value (when present)
  - Short `message` line (thinking / last outcome / error)
- **Footer (25 px):** `BLE: connected|waiting|advertising...` and `upd <ts>`.

## State styling (non-dark-blue accents)
- WAITING/DISCONNECTED: neutral gray accent.
- RUNNING: green accent.
- IDLE: amber accent.
- ERROR: red accent.

## Typography and readability
- 8×8 `framebuf` font, integer-scaled for the state line (sharp pixels, no
  smoothing). No custom font tables required on the device.
- Text is truncated to the available width; values are capped in the protocol
  layer (`doing`/`message` 256, `model`/`session` 128).
- Text is drawn with an explicit background color so redraws do not ghost.

## Implementation notes
- Direct drawing through the vendored ILI9341 driver (no framebuffer copy).
- All colors and spacing live in `ui/theme.py` and `ui/widgets.py`.
