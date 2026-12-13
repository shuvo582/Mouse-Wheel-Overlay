# Overlay / Wheel Window

Always-on-top frameless GTK window that renders the virtual wheel.

## Behavior
- RGBA-capable, undecorated, skip-taskbar, skip-pager, above.
- Position/size from config.json (size, x/y_percent); live reload on change.
- Mouse wheel over widget -> scroll injection (buttons 4/5).
- Stylus/mouse press-and-drag: pointer grabbed at press, continuous scroll
  during the drag, velocity smoothing, flick glide after release.
- Injection passthrough: InputRouter empties the window's input shape during
  each flush so XTest events reach the window beneath the overlay.
- Toggled via pinned taskbar indicator icon.
