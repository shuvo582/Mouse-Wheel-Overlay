#!/usr/bin/env python3
"""Mouse Wheel Overlay — Debian-installed entry point."""
import atexit
import os
import signal
import sys

# Support both repo layout (src/ next to main.py) and installed layout
# (/usr/share/mouse-wheel-overlay + /usr/lib/mouse-wheel-overlay).
_INSTALLED_LIB = "/usr/lib/mouse-wheel-overlay"
if os.path.isdir(_INSTALLED_LIB) and _INSTALLED_LIB not in sys.path:
    sys.path.insert(0, _INSTALLED_LIB)

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

try:
    from src.config import Config
    from src.overlay import WheelOverlay
    from src.taskbar_icon import TaskbarIcon
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from src.config import Config
    from src.overlay import WheelOverlay
    from src.taskbar_icon import TaskbarIcon


def check_x11():
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if session == "wayland":
        print("ERROR: Wayland session detected. This app requires X11.")
        sys.exit(1)


def main():
    check_x11()
    config = Config()
    app = Gtk.Application(application_id="io.github.shuvo582.MouseWheelOverlay")

    def on_activate(app):
        ui = {}

        def present_settings():
            if ui.get("settings") is None:
                from src.settings_window import SettingsWindow
                win = SettingsWindow(config, ui["overlay"],
                                     on_quit=app.quit)
                app.add_window(win)
                ui["settings"] = win
            win = ui["settings"]
            win.show_all()
            win.present()
            return win

        ui["overlay"] = WheelOverlay(config, on_open_settings=present_settings)
        overlay = ui["overlay"]
        ui["icon"] = TaskbarIcon(config, overlay, app,
                                 settings_window_factory=present_settings)
        app.hold()
        app._overlay = overlay
        app._icon = ui["icon"]
        atexit.register(overlay.shutdown)
        for sig in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, lambda *_, o=overlay: o.shutdown() or sys.exit(0))

    app.connect("activate", on_activate)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app.run(None)


if __name__ == "__main__":
    main()
