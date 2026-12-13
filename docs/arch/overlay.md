# Overlay / Wheel Window

Always-on-top frameless GTK window that renders the virtual wheel.

## Behavior
- RGBA-capable, undecorated, skip-taskbar, skip-pager, above.
- Position/size from config.json (size, x/y_percent); live reload on change.
- Mouse wheel over widget -> scroll injection (buttons 4/5).
- Stylus/mouse press-and-drag: pointer grabbed at press (to swallow the click);
  an 8 ms XQueryPointer poll reads root Y + Button1Mask and drives scrolling,
  so a lost grab cannot stop the drag. Velocity smoothing, flick glide on
  release. Poll stops when the physical button is released.
- Injection passthrough: InputRouter empties the window's input shape during
  each flush so XTest events reach the window beneath the overlay.
- Re-grab uses GDK_CURRENT_TIME (a stale press time makes XGrabPointer fail);
  GrabStatus is logged. Glide decay is clamped below 1.0.
- Settings page: slider + editable spinbox per row, debounced save, Quit button.
- Toggled via pinned taskbar indicator icon.
