"""Always-on-top overlay window hosting the virtual wheel."""
import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from .wheel_widget import WheelWidget
from .input_router import InputRouter


class WheelOverlay(Gtk.Window):
    """Frameless, transparent, always-on-top wheel widget."""

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.router = InputRouter()
        self.pen_pressed = False
        self.pen_last_y = None

        self.set_title("Mouse Wheel Overlay")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gtk.WindowType.TOPLEVEL)
        self.set_accept_focus(False)
        self.set_app_paintable(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and self.is_composited():
            self.set_visual(visual)

        self.wheel = WheelWidget(theme=config.get("theme"))
        self.add(self.wheel)

        self.apply_config()

        # Scroll input over the widget
        self.add_events(Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.BUTTON_PRESS_MASK
                        | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK
                        | Gdk.EventMask.SMOOTH_SCROLL_MASK)

        self.connect("draw", self._on_draw_background)
        self.connect("scroll-event", self._on_scroll)
        self.connect("button-press-event", self._on_button_press)
        self.connect("button-release-event", self._on_button_release)
        self.connect("motion-notify-event", self._on_motion)

        self.show_all()
        self._animation_source = None

    def apply_config(self):
        size = int(self.config.get("wheel_size"))
        self.resize(size, size)
        x, y = self.config.get("position")
        self.move(int(x), int(y))
        self.set_opacity(float(self.config.get("opacity")))
        self.wheel.set_theme(self.config.get("theme"))

    def _on_draw_background(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def _on_scroll(self, widget, event):
        mult = float(self.config.get("scroll_multiplier"))
        if event.direction == Gdk.ScrollDirection.SMOOTH:
            _, dy = event.get_scroll_deltas()
        elif event.direction == Gdk.ScrollDirection.UP:
            dy = -1.0
        elif event.direction == Gdk.ScrollDirection.DOWN:
            dy = 1.0
        else:
            dy = 0.0

        clicks = self.router.handle_scroll_delta(dy, mult)
        if clicks != 0:
            self.router.scroll(clicks)
            self._swing(dy)
        return True

    def _on_button_press(self, widget, event):
        # Tablet stylus press (button 1) starts pen-scroll mode
        if event.button == 1:
            self.pen_pressed = True
            self.pen_last_y = event.y_root
            return True
        return False

    def _on_button_release(self, widget, event):
        if event.button == 1:
            self.pen_pressed = False
            self.pen_last_y = None
            return True
        return False

    def _on_motion(self, widget, event):
        if not self.pen_pressed or self.pen_last_y is None:
            return False
        dy = event.y_root - self.pen_last_y
        self.pen_last_y = event.y_root
        sens = float(self.config.get("tablet_scroll_sensitivity"))
        clicks = self.router.pen_delta_to_clicks(dy, sens)
        if clicks != 0:
            self.router.scroll(clicks)
            self._swing(dy)
        return True

    def _swing(self, dy):
        """Rotate wheel spokes proportionally to scroll amount."""
        self.wheel.add_rotation(dy * 0.15)
