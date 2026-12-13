"""XTest-based wheel injection routed to the window beneath the overlay."""
from gi.repository import GLib
from Xlib.ext import shape
import Xlib.display
import Xlib.X
import Xlib.error

FLUSH_MS = 16
MAX_PER_FLUSH = 3  # wheel clicks per flush; caps X server load


def _install_error_handler(display):
    """Best-effort: swallow async X errors (shape on unmapped windows, etc.)."""
    handler = getattr(display, "set_error_handler", None)
    if handler is not None:
        handler(lambda err, req: True)


class InputRouter:
    """Queued, rate-limited wheel injection (buttons 4/5).

    The overlay sits under the pointer, so raw XTest events would loop back
    into the overlay itself. During each flush the overlay's input region is
    briefly emptied (X11 Shape extension) so the fake wheel events are
    delivered to the window beneath it instead.
    """

    def __init__(self, overlay_xid):
        self.display = Xlib.display.Display()
        self.win = self.display.create_resource_object("window", overlay_xid)
        _install_error_handler(self.display)
        self._queue = 0
        self._flush_id = None
        self._busy = False

    @property
    def injecting(self):
        return self._busy

    def scroll(self, clicks):
        """Queue wheel clicks; clicks > 0 = scroll up (button 4)."""
        self._queue += int(clicks)
        if self._queue and self._flush_id is None:
            self._flush_id = GLib.timeout_add(FLUSH_MS, self._flush)

    def _set_input_region(self, on):
        if on:
            geom = self.win.get_geometry()
            rects = [(0, 0, geom.width, geom.height)]
        else:
            rects = []
        self.win.shape_rectangles(shape.SO.Set, shape.SK.Input, 0, rects)
        self.display.flush()

    def _flush(self):
        step = max(-MAX_PER_FLUSH, min(MAX_PER_FLUSH, self._queue))
        if step == 0:
            self._flush_id = None
            return False
        self._queue -= step
        button = 4 if step > 0 else 5
        self._busy = True
        self._set_input_region(False)
        for _ in range(abs(step)):
            self.display.xtest_fake_input(Xlib.X.ButtonPress, button)
            self.display.xtest_fake_input(Xlib.X.ButtonRelease, button)
        self.display.flush()
        self._set_input_region(True)
        self.display.flush()
        self._busy = False
        return True
