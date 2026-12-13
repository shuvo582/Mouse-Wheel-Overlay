"""Settings window: position, size, speed, glide, direction, theme."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib


class SettingsWindow(Gtk.Window):
    def __init__(self, config, overlay, on_change=None, on_quit=None):
        super().__init__(title="Mouse Wheel Overlay — Settings")
        self.config = config
        self.overlay = overlay
        self.on_change = on_change
        self.on_quit = on_quit
        self._updating = False
        self._save_id = None
        self.set_border_width(14)
        self.set_resizable(False)
        self.connect("delete-event", self._on_delete)

        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        self.add(grid)
        row = 0

        row = self._add_slider(grid, row, "Size (px)", "size", 70, 260, 2, 0,
                               lambda: self.overlay.apply_config())
        row = self._add_slider(grid, row, "Position across %", "x_percent",
                               0, 100, 1, 0, lambda: self.overlay.apply_config())
        row = self._add_slider(grid, row, "Position down %", "y_percent",
                               0, 100, 1, 0, lambda: self.overlay.apply_config())
        row = self._add_slider(grid, row, "Speed", "speed", 0.2, 6.0, 0.1, 1)
        row = self._add_slider(grid, row, "Glide", "glide", 0.0, 0.98, 0.01, 2)

        # Direction
        self.invert = Gtk.CheckButton(label="Reverse scroll direction")
        self.invert.set_active(bool(config.get("invert")))
        self.invert.connect("toggled", self._on_invert)
        grid.attach(self.invert, 0, row, 3, 1)
        row += 1

        # Theme
        theme_box = Gtk.Box(spacing=8)
        theme_box.add(Gtk.Label(label="Theme:"))
        dark = Gtk.RadioButton.new_with_label_from_widget(None, "Dark")
        light = Gtk.RadioButton.new_with_label_from_widget(dark, "Light")
        self._theme_buttons = []
        for btn, val in ((dark, "dark"), (light, "light")):
            btn.set_active(config.get("theme") == val)
            btn.connect("toggled", self._on_theme, val)
            theme_box.add(btn)
            self._theme_buttons.append((btn, val))
        grid.attach(theme_box, 0, row, 3, 1)
        row += 1

        # Edge shortcuts + reset + quit
        btn_row = Gtk.Box(spacing=8)
        left = Gtk.Button(label="Left edge")
        left.connect("clicked",
                     lambda *_: self._set_xy(0, self.config.get("y_percent")))
        btn_row.add(left)
        right = Gtk.Button(label="Right edge")
        right.connect("clicked",
                      lambda *_: self._set_xy(100, self.config.get("y_percent")))
        btn_row.add(right)
        reset = Gtk.Button(label="Reset")
        reset.connect("clicked", self._on_reset)
        btn_row.add(reset)
        quit_btn = Gtk.Button(label="Quit")
        quit_btn.connect("clicked", self._on_quit_clicked)
        btn_row.add(quit_btn)
        grid.attach(btn_row, 0, row, 3, 1)

        self.show_all()

    # ----- helpers -------------------------------------------------------

    def _add_slider(self, grid, row, label, key, lo, hi, step, digits=0,
                    extra=None):
        grid.attach(Gtk.Label(label=label, halign=Gtk.Align.START), 0, row, 1, 1)

        value = float(self.config.get(key))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
        scale.set_value(value)
        scale.set_digits(digits)
        scale.set_hexpand(True)
        scale.set_size_request(180, -1)
        grid.attach(scale, 1, row, 1, 1)

        spin = Gtk.SpinButton.new_with_range(lo, hi, step)
        spin.set_digits(digits)
        spin.set_numeric(True)
        spin.set_value(value)
        spin.set_increments(step, step * 10)
        spin.set_size_request(84, -1)
        grid.attach(spin, 2, row, 1, 1)

        scale.connect("value-changed", self._on_scale, key, spin, digits, extra)
        spin.connect("value-changed", self._on_spin, key, scale, digits, extra)
        setattr(self, f"scale_{key}", scale)
        setattr(self, f"spin_{key}", spin)
        return row + 1

    def _on_scale(self, scale, key, spin, digits, extra):
        if self._updating:
            return
        value = scale.get_value()
        self._updating = True
        try:
            spin.set_value(value)
        finally:
            self._updating = False
        self._commit(key, value, digits, extra)

    def _on_spin(self, spin, key, scale, digits, extra):
        if self._updating:
            return
        value = spin.get_value()
        self._updating = True
        try:
            scale.set_value(value)
        finally:
            self._updating = False
        self._commit(key, value, digits, extra)

    def _commit(self, key, value, digits, extra):
        self.config.set(key, round(float(value), digits), save=False)
        self._schedule_save()
        if extra:
            extra()
        if self.on_change:
            self.on_change()

    def _schedule_save(self):
        if self._save_id is not None:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(300, self._flush_save)

    def _flush_save(self):
        self._save_id = None
        self.config.save()
        return False

    def _flush_pending_save(self):
        if self._save_id is not None:
            GLib.source_remove(self._save_id)
            self._save_id = None
        self.config.save()

    def _set_xy(self, x, y):
        self.config.set("x_percent", float(x), save=False)
        self.config.set("y_percent", float(y), save=False)
        self._schedule_save()
        self._updating = True
        try:
            for key, val in (("x_percent", x), ("y_percent", y)):
                getattr(self, f"scale_{key}").set_value(float(val))
                getattr(self, f"spin_{key}").set_value(float(val))
        finally:
            self._updating = False
        self.overlay.apply_config()

    def _on_invert(self, btn):
        self.config.set("invert", btn.get_active(), save=False)
        self._schedule_save()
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

        self._updating = True
        try:
            for k in ("size", "x_percent", "y_percent", "speed", "glide"):
                value = float(DEFAULTS[k])
                getattr(self, f"scale_{k}").set_value(value)
                getattr(self, f"spin_{k}").set_value(value)
            self.invert.set_active(bool(DEFAULTS["invert"]))
            for btn, val in self._theme_buttons:
                if val == DEFAULTS["theme"]:
                    btn.set_active(True)
        finally:
            self._updating = False
        self.overlay.apply_config()

    def _on_quit_clicked(self, *_args):
        self._flush_pending_save()
        try:
            self.overlay.shutdown()
        finally:
            if self.on_quit:
                self.on_quit()

    def _on_delete(self, *_args):
        self._flush_pending_save()
        self.hide()
        return True  # keep instance alive for reopening
