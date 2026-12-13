"""Taskbar indicator icon: left-click toggles overlay, menu for settings."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf, GLib

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
    INDICATOR_AVAILABLE = True
except (ValueError, ImportError):
    try:
        gi.require_version("AppIndicator3", "0.1")
        from gi.repository import AppIndicator3 as AppIndicator
        INDICATOR_AVAILABLE = True
    except (ValueError, ImportError):
        AppIndicator = None
        INDICATOR_AVAILABLE = False


def _make_icon_pixbuf(size=32, color=(70, 130, 200)):
    """Fallback: draw a simple wheel-like icon in-process."""
    import cairo
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surface)
    s = size / 32.0
    r, g, b = color
    cr.set_source_rgb(r / 255, g / 255, b / 255)
    cr.set_line_width(4 * s)
    cr.arc(16 * s, 16 * s, 12 * s, 0, 6.2832)
    cr.stroke()
    for i in range(4):
        a = i * 1.5708
        cr.move_to(16 * s, 16 * s)
        cr.line_to(16 * s + 12 * s * __import__("math").cos(a),
                   16 * s + 12 * s * __import__("math").sin(a))
        cr.stroke()
    cr.arc(16 * s, 16 * s, 3 * s, 0, 6.2832)
    cr.fill()
    surface.flush()
    data = bytes(surface.get_data())
    pb = GdkPixbuf.Pixbuf.new_from_data(
        data, GdkPixbuf.Colorspace.RGB, True, 8,
        size, size, surface.get_stride())
    return pb


class TaskbarIcon:
    """Pinned taskbar icon with toggle + settings menu."""

    def __init__(self, config, overlay, app):
        self.config = config
        self.overlay = overlay
        self.app = app

        if not INDICATOR_AVAILABLE:
            self.status_icon = Gtk.StatusIcon.new_from_pixbuf(
                _make_icon_pixbuf())
            self.status_icon.connect("activate", self.on_toggle)
            self.status_icon.connect("popup-menu", self.on_popup)
            return

        self.indicator = AppIndicator.Indicator.new(
            "mouse-wheel-overlay",
            "input-mouse",
            AppIndicator.IndicatorCategory.APPLICATION_STATUS,
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self._menu = self._build_menu()
        self.indicator.set_menu(self._menu)

    def _build_menu(self):
        menu = Gtk.Menu()

        item_toggle = Gtk.MenuItem(label="Show / Hide Wheel")
        item_toggle.connect("activate", self.on_toggle)
        menu.append(item_toggle)

        menu.append(Gtk.SeparatorMenuItem())

        speed_item = Gtk.MenuItem(label="Speed +10%")
        speed_item.connect("activate", self.on_speed_up)
        menu.append(speed_item)

        speed_down = Gtk.MenuItem(label="Speed -10%")
        speed_down.connect("activate", self.on_speed_down)
        menu.append(speed_down)

        size_item = Gtk.MenuItem(label="Size +20px")
        size_item.connect("activate", self.on_size_up)
        menu.append(size_item)

        size_down = Gtk.MenuItem(label="Size -20px")
        size_down.connect("activate", self.on_size_down)
        menu.append(size_down)

        theme_item = Gtk.MenuItem(label="Toggle Theme (dark/light)")
        theme_item.connect("activate", self.on_theme_toggle)
        menu.append(theme_item)

        menu.append(Gtk.SeparatorMenuItem())

        reload_item = Gtk.MenuItem(label="Reload Config")
        reload_item.connect("activate", self.on_reload)
        menu.append(reload_item)

        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", self.on_quit)
        menu.append(quit_item)

        menu.show_all()
        return menu

    def on_toggle(self, *args):
        if self.overlay.get_visible():
            self.overlay.hide()
        else:
            self.overlay.apply_config()
            self.overlay.show_all()

    def on_popup(self, icon, button, time):
        self._menu.popup(None, None, None, None, button, time)

    def _set_multiplier(self, delta):
        val = float(self.config.get("scroll_multiplier")) + delta
        val = max(0.1, min(10.0, val))
        self.config.set("scroll_multiplier", round(val, 2))

    def on_speed_up(self, *args):
        self._set_multiplier(+0.1)

    def on_speed_down(self, *args):
        self._set_multiplier(-0.1)

    def _set_size(self, delta):
        val = int(self.config.get("wheel_size")) + delta
        val = max(60, min(400, val))
        self.config.set("wheel_size", val)
        self.overlay.apply_config()

    def on_size_up(self, *args):
        self._set_size(+20)

    def on_size_down(self, *args):
        self._set_size(-20)

    def on_theme_toggle(self, *args):
        theme = "light" if self.config.get("theme") == "dark" else "dark"
        self.config.set("theme", theme)
        self.overlay.apply_config()

    def on_reload(self, *args):
        self.config.reload()
        self.overlay.apply_config()

    def on_quit(self, *args):
        self.app.quit()
