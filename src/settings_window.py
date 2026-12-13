"""Settings window: position, size, speed, glide, direction, theme."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


class SettingsWindow(Gtk.Window):
    def __init__(self, config, overlay, on_change=None):
        super().__init__(title="Mouse Wheel Overlay — Settings")
        self.config = config
        self.overlay = overlay
        self.on_change = on_change
        self.set_border_width(14)
        self.set_resizable(False)
        self.connect("delete-event", self._on_delete)

        grid = Gtk.Grid(column_spacing=10, row_spacing=10)
        self.add(grid)
        row = 0

        self._add_slider(grid, row, "Size (px)", "size", 70, 260, 2,
                         lambda v: self._apply_size(v))
        row += 1
        self._add_slider(grid, row, "Position across %", "x_percent", 0, 100, 1,
                         lambda v: self._apply_position())
        row += 1
        self._add_slider(grid, row, "Position down %", "y_percent", 0, 100, 1,
                         lambda v: self._apply_position())
        row += 1
        self._add_slider(grid, row, "Speed", "speed", 0.2, 6.0, 0.1)
        row += 1
        self._add_slider(grid, row, "Glide", "glide", 0.0, 0.98, 0.01)
        row += 1

        # Direction
        self.invert = Gtk.CheckButton(label="Reverse scroll direction")
        self.invert.set_active(bool(config.get("invert")))
        self.invert.connect("toggled", self._on_invert)
        grid.attach(self.invert, 0, row, 3, 1)
        row += 1

        # Theme
        theme_box = Gtk.Box(spacing=8)
        theme_box.add(Gtk.Label(label="Theme:"))
        for label, val in (("Dark", "dark"), ("Light", "light")):
            btn = Gtk.RadioButton.new_with_label_from_widget(
                None if val == "dark" else self._theme_dark_btn, label)
            if val == "dark":
                self._theme_dark_btn = btn
            btn.set_active(config.get("theme") == val)
            btn.connect("toggled", self._on_theme, val)
            theme_box.add(btn)
        grid.attach(theme_box, 0, row, 3, 1)
        row += 1

        # Edge shortcuts + reset
        btn_row = Gtk.Box(spacing=8)
        left = Gtk.Button(label="Left edge")
        left.connect("clicked", lambda *_: self._set_xy(0, self.config.get("y_percent")))
        btn_row.add(left)
        right = Gtk.Button(label="Right edge")
        right.connect("clicked", lambda *_: self._set_xy(100, self.config.get("y_percent")))
        btn_row.add(right)
        reset = Gtk.Button(label="Reset")
        reset.connect("clicked", self._on_reset)
        btn_row.add(reset)
        grid.attach(btn_row, 0, row, 3, 1)

        self.show_all()

    # ----- helpers -------------------------------------------------------

    def _add_slider(self, grid, row, label, key, lo, hi, step, extra=None):
        grid.attach(Gtk.Label(label=label, halign=Gtk.Align.START), 0, row, 3, 1)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
        scale.set_value(float(self.config.get(key)))
        scale.set_hexpand(True)
        scale.connect("value-changed", self._on_slider, key, extra)
        grid.attach(scale, 0, row + 1, 3, 1)
        setattr(self, f"scale_{key}", scale)

    def _on_slider(self, scale, key, extra=None):
        self.config.set(key, round(float(scale.get_value()), 2))
        if extra:
            extra()
        if self.on_change:
            self.on_change()

    def _apply_size(self, _v=None):
        self.overlay.apply_config()

    def _apply_position(self):
        self.overlay.apply_config()

    def _set_xy(self, x, y):
        self.config.set("x_percent", x)
        self.config.set("y_percent", y)
        self.scale_x_percent.set_value(x)
        self.scale_y_percent.set_value(y)
        self.overlay.apply_config()

    def _on_invert(self, btn):
        self.config.set("invert", btn.get_active())
        if self.on_change:
            self.on_change()

    def _on_theme(self, btn, val):
        if not btn.get_active():
            return
        self.config.set("theme", val)
        self.overlay.apply_config()

    def _on_reset(self, *_args):
        from .config import DEFAULTS
        for k, v in DEFAULTS.items():
            self.config.set(k, v, save=False)
        self.config.save()
        for k in ("size", "x_percent", "y_percent", "speed", "glide"):
            getattr(self, f"scale_{k}").set_value(float(v if k in ("x_percent", "y_percent") else self.config.get(k)))
        self.invert.set_active(bool(self.config.get("invert")))
        self.overlay.apply_config()

    def _on_delete(self, *_args):
        self.hide()
        return True  # keep instance alive for reopening
