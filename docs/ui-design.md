# UI Design — PulseScreen (strict)

## Hard rules
- **NO dark blue themes.** Do not use dark navy/indigo/slate-blue as background or theme base. Allowed accents/examples: green, amber, red, teal (not dark blue), charcoal, orange. Prefer light/neutral/warm backgrounds (off-white, light gray, warm sand) with near-black/dark gray text.
- **NO rounded corners.** All panels, badges, dividers, buttons (if any) are sharp rectangles. Straight lines only.

## Screen layout (320×240, portrait)
- **Top bar:** app name `PulseScreen` + BLE/connection indicator (sharp blocks/text). Height small.
- **Main area:**
  - Large **STATE** text (e.g. `WAITING`, `RUNNING`, `IDLE`, `ERROR`, `CONNECTED`)
  - `Doing:` + value (primary)
  - `Model:` + value (primary)
  - `Session:` + value (if present)
- **Bottom bar:** `Last update:` + time/age, and optional short message line (especially on error)

## State styling (non-dark-blue accents)
- WAITING/DISCONNECTED: neutral background, charcoal/gray accents.
- RUNNING: green/teal accent (not dark blue).
- IDLE/CONNECTED: amber/neutral accent.
- ERROR: red accent.

## Typography and readability
- Use crisp, legible fonts available in MicroPython build (document chosen font approach). Prioritize clarity over decoration.
- Truncate long strings with ellipsis where needed; avoid overlapping.

## Implementation notes
- Prefer direct framebuffer/drawing primitives via ILI9341 driver for full control.
- Centralize all colors and spacing in `ui/theme.py`.