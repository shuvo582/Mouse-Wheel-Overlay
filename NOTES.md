# NOTES

## Project
Mouse Wheel Overlay — GTK3 overlay widget providing a virtual scroll wheel for graphics-tablet users on X11.

## Decisions
- Stack: Python 3.12 + PyGObject (GTK3) + python-xlib (XTest).
- X11 session confirmed (DISPLAY=:0.0); Wayland not targeted.
- Taskbar toggle = dedicated pinned indicator icon (AppIndicator), left-click toggles overlay.
- Scroll injection: XTestFakeButtonEvent buttons 4/5, queued + rate-limited (max 3 clicks per
  16 ms flush) so a flick can't flood the X server (PC-crash fix).
- Injection passthrough: overlay input region emptied (X11 Shape ext, SK.Input) during each flush
  so fake events land on the window beneath instead of looping back into the overlay.
- Fix A (2026-12): the pointer grab held during a drag routed XTest clicks back to the overlay, and
  the raw-xlib Shape toggline was being overridden by GTK. Now each flush pulses the grab off,
  empties the input region through Gdk.Window.input_shape_combine_region(), flushes both
  connections (Gdk.flush + XSync) before injecting, then re-acquires the grab. WHEEL_DEBUG=1 logs
  press/release/grab/inject.
- Tablet input: stylus press-and-drag on widget grabs the pointer; continuous scroll during drag,
  velocity smoothing, flick glide on release.
- Local build only (Feature.md overrides Agents.md CI rule); .deb via build_deb.sh + packaging/.

## Gotchas
- GTK overlay must be undecorated + RGBA; use visual depth check for transparency.
- XTest scroll injection works only on X11; guard with session check.
- Input region must go through gdk_window.shape_input_region() (modifies GDK window, not widget);
  direct X override gets overridden by GTK. Widget appears clicks-invisible mid-injection.
- AppIndicator needs a StatusNotifierItem host on the session bus. XFCE's default (XEmbed)
  sys-tray has no StatusNotifierWatcher, so an Ayatana indicator renders nothing; we detect the
  missing host and fall back to Gtk.StatusIcon. Settings are also reachable by right-clicking the
  wheel body (no tray needed).
- Pin-to-taskbar is manual (DE limitation); icon always present so pinning works.

## Conventions
- src/ modules: overlay, wheel_widget, input_router, taskbar_icon, config.
- Config: ~/.config/mouse-wheel-overlay/config.json, live reload.
- Feature docs in docs/arch/<feature>.md (<=60 lines each).
