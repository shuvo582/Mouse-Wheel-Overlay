"""Custom Cairo-drawn wheel widget with rotating spokes."""
import math

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib


class WheelWidget(Gtk.DrawingArea):
    """Draws a wheel whose spokes rotate with scroll amount."""

    SPOKES = 8

    def __init__(self, theme="dark"):
        super().__init__()
        self.rotation = 0.0  # radians
        self.theme = theme
        self.set_halign(Gtk.Align.FILL)
        self.set_valign(Gtk.Align.FILL)

    def set_theme(self, theme):
        self.theme = theme
        self.queue_draw()

    def add_rotation(self, radians):
        self.rotation = (self.rotation + radians) % (2 * math.pi)
        self.queue_draw()

    def animate_to(self, target, duration_ms=150):
        """Animate rotation from current value to target (radians)."""
        start = self.rotation
        steps = max(1, duration_ms // 16)
        delta_per_step = (target - start) / steps

        def step():
            nonlocal steps
            self.add_rotation(delta_per_step)
            steps -= 1
            return steps > 0

        GLib.timeout_add(16, step)

    def do_draw(self, cr):
        alloc = self.get_allocation()
        size = min(alloc.width, alloc.height)
        cx, cy = alloc.width / 2, alloc.height / 2
        radius = size / 2 - 6

        dark = self.theme == "dark"
        bg = (0.16, 0.18, 0.22) if dark else (0.92, 0.92, 0.95)
        body = (0.28, 0.32, 0.40) if dark else (0.55, 0.58, 0.65)
        rim = (0.45, 0.52, 0.62) if dark else (0.30, 0.34, 0.42)
        spoke = (0.70, 0.78, 0.90) if dark else (0.18, 0.22, 0.30)
        fg = (0.90, 0.92, 0.95) if dark else (0.15, 0.17, 0.22)

        # Rim (outer ring)
        cr.set_source_rgb(*rim)
        cr.set_line_width(8)
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.stroke()

        # Body (inner disc)
        cr.set_source_rgb(*body)
        cr.arc(cx, cy, radius - 6, 0, 2 * math.pi)
        cr.fill()

        # Spokes rotating with scroll
        cr.set_source_rgb(*spoke)
        cr.set_line_width(5)
        for i in range(self.SPOKES):
            angle = self.rotation + i * (2 * math.pi / self.SPOKES)
            cr.move_to(cx, cy)
            cr.line_to(cx + math.cos(angle) * (radius - 8),
                       cy + math.sin(angle) * (radius - 8))
            cr.stroke()

        # Hub
        cr.set_source_rgb(*fg)
        cr.arc(cx, cy, 10, 0, 2 * math.pi)
        cr.fill()

        # Direction hint: top notch arrow
        cr.set_source_rgb(*fg)
        cr.move_to(cx, cy - radius + 2)
        cr.line_to(cx - 6, cy - radius + 14)
        cr.line_to(cx + 6, cy - radius + 14)
        cr.close_path()
        cr.fill()
