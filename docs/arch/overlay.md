# Overlay / Wheel Window

Always-on-top frameless GTK window that renders the virtual wheel.

## Behavior
- RGBA-capable, undecorated, skip-taskbar, skip-pager, above.
- Position/size from config.json; live reload on change.
- Mouse wheel over widget -> scroll injection (buttons 4/5).
- Stylus press-and-drag -> vertical deltas -> wheel clicks.
- Toggled via pinned taskbar indicator icon.
