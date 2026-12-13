"""Vertical ridged scroll-wheel renderer (Cairo port of Pen scroll wheel.html).

A wheel viewed edge-on: metallic rounded frame, dark inner track, and ridges
that slide vertically with 3D cosine perspective, bunching toward top/bottom.
"""
import math

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


ACCENT = {"dark": (0.30, 0.70, 0.84), "light": (0.12, 0.44, 0.55)}


class WheelWidget(Gtk.DrawingArea):
    """Draws a vertical ridged cylinder; rotation is in radians."""

    RIDGE_PERIOD = math.pi / 13.0

    def __init__(self, theme="dark"):
        super().__init__()
        self.rotation = 0.0
        self.theme = theme
        self.set_halign(Gtk.Align.FILL)
        self.set_valign(Gtk.Align.FILL)

    def set_theme(self, theme):
        self.theme = theme
        self.queue_draw()

    def add_rotation(self, radians):
        self.rotation = (self.rotation + radians) % (2 * math.pi)
        self.queue_draw()

    def do_draw(self, cr):
        alloc = self.get_allocation()
        w, h = alloc.width, alloc.height
        if w <= 0 or h <= 0:
            return

        theme = self.theme
        accent = ACCENT[theme]

        # Outer metallic frame (vertical gradient across width)
        r_outer = w * 0.42
        self._round_rect(cr, 0, 0, w, h, r_outer)
        g = cairo.LinearGradient(0, 0, w, 0)
        if theme == "dark":
            stops = [(0, 0.52, 0.56, 0.59), (0.2, 0.90, 0.92, 0.93),
                     (0.5, 0.60, 0.64, 0.66), (0.8, 0.90, 0.92, 0.93),
                     (1, 0.48, 0.51, 0.54)]
        else:
            stops = [(0, 0.42, 0.45, 0.48), (0.2, 0.85, 0.87, 0.88),
                     (0.5, 0.55, 0.58, 0.61), (0.8, 0.85, 0.87, 0.88),
                     (1, 0.38, 0.41, 0.44)]
        for pos, rr, gg, bb in stops:
            g.add_color_stop_rgba(pos, rr, gg, bb, 1)
        cr.set_source(g)
        cr.fill()

        # Dark bezel
        m = w * 0.13
        self._round_rect(cr, m, m, w - 2 * m, h - 2 * m, r_outer * 0.7)
        cr.set_source_rgb(0.02, 0.03, 0.04)
        cr.fill()

        # Inner track
        x0, y0 = m * 1.5, m * 1.5
        tw, th = w - 3 * m, h - 3 * m
        cy, radius = y0 + th / 2, th / 2

        cr.save()
        self._round_rect(cr, x0, y0, tw, th, r_outer * 0.45)
        cr.clip()
        g = cairo.LinearGradient(0, y0, 0, y0 + th)
        g.add_color_stop_rgba(0, 0.04, 0.05, 0.06, 1)
        g.add_color_stop_rgba(0.5, 0.17, 0.19, 0.21, 1)
        g.add_color_stop_rgba(1, 0.04, 0.05, 0.06, 1)
        cr.set_source(g)
        cr.rectangle(x0, y0, tw, th)
        cr.fill()

        # Ridges: a = k*period + rotation; cosine gives perspective bunching
        rot = self.rotation
        period = self.RIDGE_PERIOD
        k0 = math.floor((-math.pi / 2 - rot) / period) - 1
        k1 = math.ceil((math.pi / 2 - rot) / period) + 1
        for k in range(k0, k1 + 1):
            a = k * period + rot
            c = math.cos(a)
            if c < 0.06:
                continue
            y = cy + radius * math.sin(a)
            ridge_h = max(1.0, period * radius * c * 0.62)
            luma = c * c
            is_mark = ((k % 13) + 13) % 13 == 0
            if is_mark:
                cr.set_source_rgba(accent[0], accent[1], accent[2],
                                   0.55 + 0.45 * luma)
            else:
                cr.set_source_rgb(
                    (50 + luma * 110) / 255,
                    (56 + luma * 114) / 255,
                    (62 + luma * 118) / 255)
            cr.rectangle(x0, y - ridge_h / 2, tw, ridge_h)
            cr.fill()
            # Top highlight on each ridge
            cr.set_source_rgba(1, 1, 1, 0.28 * luma)
            cr.rectangle(x0, y - ridge_h / 2, tw, max(0.6, ridge_h * 0.18))
            cr.fill()

        # Cylindrical shading overlay
        g = cairo.LinearGradient(0, y0, 0, y0 + th)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.85)
        g.add_color_stop_rgba(0.28, 0, 0, 0, 0)
        g.add_color_stop_rgba(0.42, 1, 1, 1, 0.14)
        g.add_color_stop_rgba(0.52, 1, 1, 1, 0)
        g.add_color_stop_rgba(0.75, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
        cr.set_source(g)
        cr.rectangle(x0, y0, tw, th)
        cr.fill()

        g = cairo.LinearGradient(x0, 0, x0 + tw, 0)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.55)
        g.add_color_stop_rgba(0.15, 0, 0, 0, 0)
        g.add_color_stop_rgba(0.85, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
        cr.set_source(g)
        cr.rectangle(x0, y0, tw, th)
        cr.fill()

        cr.restore()

    @staticmethod
    def _round_rect(cr, x, y, w, h, r):
        r = min(r, w / 2, h / 2)
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
