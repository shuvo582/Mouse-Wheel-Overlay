#!/usr/bin/env python3
"""Mouse Wheel Overlay — entry point."""
import os
import signal
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

from src.config import Config
from src.overlay import WheelOverlay
from src.taskbar_icon import TaskbarIcon


def check_x11():
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if session == "wayland":
        print("ERROR: Wayland session detected. This app requires X11.")
        sys.exit(1)
    try:
        Gdk.Screen.get_default()
    except Exception as e:
        print(f"ERROR: Cannot open X display: {e}")
        sys.exit(1)


def main():
    check_x11()
    config = Config()
    app = Gtk.Application(application_id="io.github.shuvo582.MouseWheelOverlay")

    def on_activate(app):
        overlay = WheelOverlay(config)
        icon = TaskbarIcon(config, overlay, app)
        app.hold()
        # keep references
        app._overlay = overlay
        app._icon = icon

    app.connect("activate", on_activate)
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    try:
        app.run(None)
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
