"""Always-on-top vertical wheel overlay: drag to scroll, flick to glide."""
import math

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from .wheel_widget import WheelWidget
from .input_router import InputRouter, dbg

PX_PER_CLICK = 30.0   # pen pixels travelled per injected wheel click
MAX_FLICK_PX = 400.0  # cap px per 16 ms frame so a flick cannot flood X
FLICK_MIN = 50.0       # minimum velocity (px/frame) to start a glide
GLIDE_STOP = 0.05      # velocity at which the glide ends

GRAB_MASK = (Gdk.EventMask.BUTTON_PRESS_MASK
             | Gdk.EventMask.BUTTON_RELEASE_MASK
             | Gdk.EventMask.POINTER_MOTION_MASK)


class WheelOverlay(Gtk.Window):
    def __init__(self, config, on_position_change=None, on_open_settings=None):
        super().__init__()
        self.config = config
        self.on_position_change = on_position_change
        self.on_open_settings = on_open_settings
        self.router = None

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

        # Drag state (mirrors the HTML demo)
        self.pressed = False
        self.last_y = None
        self.last_move_time = 0
        self.velocity = 0.0      # px per 16 ms frame
        self.pending_px = 0.0    # fractional scroll accumulator
        self.glide_id = None
        self._poll_id = None
        self._saw_down = False    # poll has seen Button1 pressed this drag

        self.connect("draw", self._on_draw_background)
        self.connect("scroll-event", self._on_scroll)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("hide", self._on_hide)

        self.show_all()
        self.router = InputRouter(self)
        dbg("overlay xid=%d" % self.get_window().get_xid())

    # ----- layout -----------------------------------------------------

    def apply_config(self):
        size = int(self.config.get("size"))
        self.resize(max(40, int(size * 0.5)), size)
        x, y = self._pixel_position()
        self.move(x, y)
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

    # ----- helpers ------------------------------------------------------

    def _dir(self):
        return -1.0 if self.config.get("invert") else 1.0

    def _emit(self, scroll_px):
        """Inject scroll_px (>0 = scroll down) using the click accumulator."""
        if self.router is None:
            return
        self.pending_px += scroll_px
        clicks = math.trunc(self.pending_px / PX_PER_CLICK)
        if clicks:
            self.pending_px -= clicks * PX_PER_CLICK
            self.router.scroll(-clicks)  # router: + = up (button 4)
            self.wheel.add_rotation(-clicks * 0.02)

    # ----- mouse wheel over the overlay --------------------------------

    def _on_scroll(self, widget, event):
        if self.router is not None and self.router.injecting:
            return True  # ignore our own injected events, break any loop
        if event.direction == Gdk.ScrollDirection.SMOOTH:
            ok, _dx, dy = event.get_scroll_deltas()
            if not ok:
                dy = 0.0
        elif event.direction == Gdk.ScrollDirection.UP:
            dy = -3.0
        elif event.direction == Gdk.ScrollDirection.DOWN:
            dy = 3.0
        else:
            dy = 0.0
        if dy:
            speed = float(self.config.get("speed"))
            self._emit(dy * speed * PX_PER_CLICK * self._dir() / 3.0)
        return True

    # ----- injection passthrough (Fix A) ---------------------------------

    def _set_input_shape(self, on):
        """Toggle the GTK input region so injected clicks fall through."""
        win = self.get_window()
        if win is None:
            return
        if on:
            w, h = win.get_width(), win.get_height()
            region = cairo.Region(cairo.RectangleInt(0, 0, max(1, w), max(1, h)))
        else:
            region = cairo.Region()  # empty -> click-through
        win.input_shape_combine_region(region, 0, 0)

    def _release_pointer(self):
        try:
            seat = Gdk.Display.get_default().get_default_seat()
            seat.ungrab()
            dbg("seat.ungrab()")
        except Exception as exc:  # pragma: no cover - defensive
            dbg("ungrab failed: %s" % exc)

    def _acquire_pointer(self):
        if not self.pressed:
            return
        try:
            # CURRENT_TIME: a stale press timestamp makes XGrabPointer fail.
            status = Gdk.pointer_grab(self.get_window(), True, GRAB_MASK,
                                      None, None, Gdk.CURRENT_TIME)
            dbg("pointer_grab re-acquired: %s" % status)
        except Exception as exc:  # pragma: no cover - defensive
            dbg("regrab failed: %s" % exc)

    def begin_passthrough(self):
        """Make the beneath-window the delivery target for fake events."""
        self._release_pointer()
        self._set_input_shape(False)
        Gdk.flush()

    def end_passthrough(self):
        """Restore the overlay so it keeps receiving pen motion."""
        self._set_input_shape(True)
        self._acquire_pointer()
        Gdk.flush()

    def shutdown(self):
        """Release any grab and restore the input region on exit."""
        self._stop_glide()
        self._stop_poll()
        try:
            if self.pressed:
                self._release_pointer()
                self.pressed = False
                self.last_y = None
            self._set_input_shape(True)
        except Exception:  # pragma: no cover - display may be gone
            pass
        if self.router is not None:
            self.router.shutdown()

    # ----- press / drag / release on the wheel body ---------------------

    def _on_press(self, widget, event):
        if event.button == 3:
            if self.on_open_settings is not None:
                self.on_open_settings()
            return True
        if event.button != 1:
            return False
        self._stop_glide()
        self._stop_poll()
        try:
            status = Gdk.pointer_grab(self.get_window(), True, GRAB_MASK,
                                      None, None, event.time)
            dbg("press: grab %s" % status)
        except Exception as exc:  # pragma: no cover - defensive
            dbg("press grab failed: %s" % exc)
        self.pressed = True
        self._saw_down = False
        self.last_y = event.y_root
        self.last_move_time = GLib.get_monotonic_time()
        self.velocity = 0.0
        self.pending_px = 0.0
        self._poll_id = GLib.timeout_add(8, self._poll_drag)
        return True

    def _stop_poll(self):
        if self._poll_id is not None:
            GLib.source_remove(self._poll_id)
            self._poll_id = None

    def _poll_drag(self):
        """Track the real pointer while pressed; independent of the grab."""
        if not self.pressed or self.router is None:
            self._poll_id = None
            return False
        try:
            _x, y, down = self.router.query_pointer()
        except Exception as exc:  # pragma: no cover - display may be gone
            dbg("query_pointer failed: %s" % exc)
            self._poll_id = None
            return False
        if down:
            self._saw_down = True
        elif self._saw_down:
            # Mask confirmed the press earlier, so this is a real release
            # (covers a lost button-release event).
            self._poll_id = None  # this source ends when we return False
            self._finish_drag()
            return False

        now = GLib.get_monotonic_time()
        if self.last_y is not None:
            dy = y - self.last_y
            if dy:
                dt = max(4.0, (now - self.last_move_time) / 1000.0)
                self.last_move_time = now
                speed = float(self.config.get("speed"))
                scroll_px = dy * speed * self._dir()
                self.velocity = 0.6 * self.velocity + 0.4 * (scroll_px * 16.0 / dt)
                self.velocity = max(-MAX_FLICK_PX,
                                    min(MAX_FLICK_PX, self.velocity))
                self._emit(scroll_px)
        self.last_y = y
        return True

    def _finish_drag(self, start_glide=True):
        self._stop_poll()
        if not self.pressed:
            return
        self.pressed = False
        self.last_y = None
        self._saw_down = False
        try:
            Gdk.pointer_ungrab(Gdk.CURRENT_TIME)
        except Exception:  # pragma: no cover - display may be gone
            pass
        dbg("drag finished (glide=%s)" % start_glide)
        if start_glide and self.config.get("glide", 0) > 0 \
                and abs(self.velocity) > FLICK_MIN:
            self._start_glide()

    def _on_hide(self, *_args):
        self._stop_glide()
        self._stop_poll()
        if self.pressed:
            self.pressed = False
            self.last_y = None
        self._release_pointer()

    def _on_release(self, widget, event):
        if event.button != 1 or not self.pressed:
            return False
        self._finish_drag()
        return True

    # ----- glide (flick momentum) ---------------------------------------

    def _start_glide(self):
        # Clamp below 1.0 so a stale/hand-edited config cannot spin forever.
        decay = min(0.98, max(0.0, float(self.config.get("glide"))))

        def step():
            self.velocity *= decay
            self._emit(self.velocity)
            if abs(self.velocity) < GLIDE_STOP:
                self.glide_id = None
                return False
            return True

        self.glide_id = GLib.timeout_add(16, step)

    def _stop_glide(self):
        if self.glide_id is not None:
            GLib.source_remove(self.glide_id)
            self.glide_id = None
        self.velocity = 0.0
