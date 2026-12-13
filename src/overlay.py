"""Always-on-top vertical wheel overlay: drag to scroll, flick to glide."""
import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from .wheel_widget import WheelWidget
from .input_router import InputRouter

DRAG_THRESHOLD = 3.0  # px before a press becomes a scroll drag


class WheelOverlay(Gtk.Window):
    def __init__(self, config, on_position_change=None):
        super().__init__()
        self.config = config
        self.on_position_change = on_position_change
        self.router = InputRouter()

        self.set_title("Mouse Wheel Overlay")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_app_paintable(True)
        self.set_accept_focus(False)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and self.is_composited():
            self.set_visual(visual)

        self.wheel = WheelWidget(theme=config.get("theme"))
        self.add(self.wheel)
        self.apply_config()

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK
                        | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK
                        | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.SMOOTH_SCROLL_MASK)

        # Drag state
        self.pressed = False
        self.last_y = None
        self.pending_px = 0.0     # fractional accumulated scroll
        self.velocity = 0.0
        self.last_move_time = 0
        self.glide_id = None

        self.connect("draw", self._on_draw_background)
        self.connect("scroll-event", self._on_scroll)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("motion-notify-event", self._on_motion)

        self.show_all()

    # ----- layout -----------------------------------------------------

    def apply_config(self):
        size = int(self.config.get("size"))
        self.resize(max(40, int(size * 0.5)), size)
        x, y = self._pixel_position()
        self.move(x, y)
        self.set_opacity(1.0)
        self.wheel.set_theme(self.config.get("theme"))

    def _pixel_position(self):
        sw = self.get_screen().get_width()
        sh = self.get_screen().get_height()
        w = max(40, int(self.config.get("size") * 0.5))
        h = int(self.config.get("size"))
        x = int(self.config.get("x_percent") / 100.0 * max(1, sw - w))
        y = int(self.config.get("y_percent") / 100.0 * max(1, sh - h))
        return x, y

    # ----- transparent background --------------------------------------

    def _on_draw_background(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    # ----- mouse wheel over the overlay --------------------------------

    def _on_scroll(self, widget, event):
        if event.direction == Gdk.ScrollDirection.SMOOTH:
            ok, dx, dy = event.get_scroll_deltas()
            if not ok:
                dy = 0.0
        elif event.direction == Gdk.ScrollDirection.UP:
            dy = -3.0
        elif event.direction == Gdk.ScrollDirection.DOWN:
            dy = 3.0
        else:
            dy = 0.0
        if dy:
            self._inject(dy * float(self.config.get("speed")))
            self.wheel.add_rotation(dy * 0.02)
        return True

    # ----- press / drag / release on the wheel body ---------------------

    def _on_press(self, widget, event):
        if event.button == 1:
            self._stop_glide()
            self.pressed = True
            self.last_y = event.y_root
            self.pending_px = 0.0
            self.velocity = 0.0
            self.last_move_time = event.time
            return True
        return False

    def _on_motion(self, widget, event):
        if not self.pressed or self.last_y is None:
            return False
        dy = event.y_root - self.last_y
        self.last_y = event.y_root
        now = event.time
        dt = max(4, now - self.last_move_time)
        self.last_move_time = now
        # velocity: px/s smoothed
        self.velocity = 0.6 * self.velocity + 0.4 * (dy * 1000.0 / dt)

        scroll_px = dy * float(self.config.get("speed"))
        if self.config.get("invert"):
            scroll_px = -scroll_px
        self.pending_px += scroll_px
        clicks = int(self.pending_px)
        if clicks != 0:
            self.pending_px -= clicks
            self.router.scroll(-clicks)
            self.wheel.add_rotation(-clicks * 0.02)
        return True

    def _on_release(self, widget, event):
        if event.button == 1 and self.pressed:
            self.pressed = False
            self.last_y = None
            # flick glide: decay velocity after release
            if self.config.get("glide", 0) > 0 and abs(self.velocity) > 50:
                self._start_glide()
            return True
        return False

    # ----- glide (flick momentum) ---------------------------------------

    def _start_glide(self):
        decay = float(self.config.get("glide"))

        def step():
            self.velocity *= decay
            px = self.velocity / 1000.0 * 16.0  # px per 16ms frame
            if self.config.get("invert"):
                px = -px
            self.pending_px += px * float(self.config.get("speed"))
            clicks = int(self.pending_px)
            if clicks != 0:
                self.pending_px -= clicks
                self.router.scroll(-clicks)
                self.wheel.add_rotation(-clicks * 0.02)
            if abs(self.velocity) < 20:
                self.glide_id = None
                return False
            return True

        self.glide_id = GLib.timeout_add(16, step)

    def _stop_glide(self):
        if self.glide_id is not None:
            GLib.source_remove(self.glide_id)
            self.glide_id = None
        self.velocity = 0.0

    # ----- scroll injection ----------------------------------------------

    def _inject(self, amount_px):
        """Inject smooth-ish scroll; amount_px positive = scroll down."""
        self.pending_px += amount_px
        clicks = int(self.pending_px)
        if clicks != 0:
            self.pending_px -= clicks
            self.router.scroll(-clicks)
