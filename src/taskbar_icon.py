"""Taskbar indicator icon: Show/Hide, Settings, Quit."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf, Gio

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


def _sni_host_present():
    """True when a StatusNotifierItem host owns the session bus name, so an
    AppIndicator will actually be rendered. XFCE's default (XEmbed) sys-tray
    has no SNI watcher either registered, so we must fall back to
    Gtk.StatusIcon there or the icon never appears."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        proxy = Gio.DBusProxy.new_sync(
            bus, Gio.DBusProxyFlags.NONE, None,
            "org.freedesktop.DBus", "/org/freedesktop/DBus",
            "org.freedesktop.DBus", None)
        names = proxy.call_sync("ListNames", None,
                                Gio.DBusCallFlags.NONE, 1000, None)
        return "org.kde.StatusNotifierWatcher" in names.unpack()[0]
    except Exception:
        return False


def _make_icon_pixbuf(size=32, color=(0.12, 0.44, 0.55)):
    """Draw a wheel-like icon in-process (no asset files needed)."""
    import cairo
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surface)
    cr.set_source_rgb(*color)
    cr.set_line_width(size * 0.12)
    cr.arc(size / 2, size / 2, size * 0.38, 0, 6.2832)
    cr.stroke()
    for i in range(4):
        a = i * 1.5708
        cr.move_to(size / 2, size / 2)
        cr.line_to(size / 2 + size * 0.38 * __import__("math").cos(a),
                   size / 2 + size * 0.38 * __import__("math").sin(a))
        cr.stroke()
    surface.flush()
    data = bytes(surface.get_data())
    return GdkPixbuf.Pixbuf.new_from_data(
        data, GdkPixbuf.Colorspace.RGB, True, 8,
        size, size, surface.get_stride())


class TaskbarIcon:
    def __init__(self, config, overlay, app, settings_window_factory=None):
        self.config = config
        self.overlay = overlay
        self.app = app
        self.settings_window = None
        self.settings_window_factory = settings_window_factory
        self._build()

    def _build(self):
        if not INDICATOR_AVAILABLE or not _sni_host_present():
            self.status_icon = Gtk.StatusIcon.new_from_pixbuf(_make_icon_pixbuf())
            self.status_icon.connect("activate", self.on_toggle)
            self.status_icon.connect("popup-menu", self.on_popup)
            return
        self.indicator = AppIndicator.Indicator.new(
            "mouse-wheel-overlay", "input-mouse",
            AppIndicator.IndicatorCategory.APPLICATION_STATUS)
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_menu(self._build_menu())

    def _build_menu(self):
        menu = Gtk.Menu()
        toggle = Gtk.MenuItem(label="Show / Hide Wheel")
        toggle.connect("activate", self.on_toggle)
        menu.append(toggle)
        settings = Gtk.MenuItem(label="Settings…")
        settings.connect("activate", self.on_settings)
        menu.append(settings)
        menu.append(Gtk.SeparatorMenuItem())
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
        self._build_menu().popup(None, None, None, None, button, time)

    def on_settings(self, *args):
        if self.settings_window is None:
            if self.settings_window_factory:
                self.settings_window = self.settings_window_factory()
            else:
                from .settings_window import SettingsWindow
                self.settings_window = SettingsWindow(
                    self.config, self.overlay)
        else:
            self.settings_window.show_all()
            self.settings_window.present()

    def on_quit(self, *args):
        self.app.quit()
