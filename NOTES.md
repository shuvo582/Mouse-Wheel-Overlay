# NOTES

## Project
Mouse Wheel Overlay — GTK3 overlay widget providing a virtual scroll wheel for graphics-tablet users on X11.

## Decisions
- Stack: Python 3.12 + PyGObject (GTK3) + python-xlib (XTest).
- X11 session confirmed (DISPLAY=:0.0); Wayland not targeted.
- Taskbar toggle = dedicated pinned indicator icon (AppIndicator), left-click toggles overlay.
- Scroll injection: XTestFakeButtonEvent buttons 4/5 targeted at window under cursor.
- Tablet input: stylus press-and-drag on widget converts motion deltas to wheel clicks.
- Local build only (Feature.md overrides Agents.md CI rule).

## Gotchas
- GTK overlay must be undecorated + RGBA; use visual depth check for transparency.
- XTest scroll injection works only on X11; guard with session check.
- AppIndicator may need StatusNotifierItem fallback if DE lacks appindicator support.
- Pin-to-taskbar is manual (DE limitation); icon always present so pinning works.

## Conventions
- src/ modules: overlay, wheel_widget, input_router, taskbar_icon, config.
- Config: ~/.config/mouse-wheel-overlay/config.json, live reload.
- Feature docs in docs/arch/<feature>.md (<=60 lines each).
