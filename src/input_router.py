"""XTest-based wheel injection routed to the window beneath the overlay.

The overlay sits under the pointer, so raw XTest events would loop back into
the overlay itself. Fix A: while the pen drags, the overlay holds a pointer
grab for motion. Around each injection the overlay briefly releases that grab
and empties its input region (through GTK, not raw Xlib), so the fake wheel
events land on the window beneath; the grab is then re-acquired.
"""
import os
import sys
import time

from gi.repository import GLib
import Xlib.display
import Xlib.X
import Xlib.error

FLUSH_MS = 16
MAX_PER_FLUSH = 6   # wheel clicks per flush; fewer grab/shape toggles
MAX_QUEUE = 24      # drop backlog beyond this so a flick can't peg the CPU
ECHO_GUARD_MS = 40  # ignore our own injected scroll events just after a flush

DEBUG = os.environ.get("WHEEL_DEBUG") == "1"


def dbg(msg):
    if DEBUG:
        print("[wheel] %s" % msg, file=sys.stderr, flush=True)


def _install_error_handler(display):
    """Best-effort: swallow async X errors (shape on unmapped windows, etc.)."""
    handler = getattr(display, "set_error_handler", None)
    if handler is not None:
        handler(lambda err, req: True)


class InputRouter:
    """Queued, rate-limited wheel injection (buttons 4/5)."""

    def __init__(self, overlay):
        # overlay is the WheelOverlay; it owns the GTK window, input region
        # and pointer grab, so the passthrough dance lives there.
        self.overlay = overlay
        self.display = Xlib.display.Display()
        _install_error_handler(self.display)
        self._queue = 0
        self._flush_id = None
        self._busy = False
        self._last_inject_s = 0.0

    @property
    def injecting(self):
        if self._busy:
            return True
        # Events our own XTest flush queued can reach GTK after _busy drops.
        return (time.monotonic() - self._last_inject_s) * 1000.0 < ECHO_GUARD_MS

    def scroll(self, clicks):
        """Queue wheel clicks; clicks > 0 = scroll up (button 4)."""
        self._queue += int(clicks)
        self._queue = max(-MAX_QUEUE, min(MAX_QUEUE, self._queue))
        if self._queue and self._flush_id is None:
            self._flush_id = GLib.timeout_add(FLUSH_MS, self._flush)

    def _flush(self):
        step = max(-MAX_PER_FLUSH, min(MAX_PER_FLUSH, self._queue))
        if step == 0:
            self._flush_id = None
            self._last_inject_s = time.monotonic()
            return False
        self._queue -= step
        button = 4 if step > 0 else 5
        self._busy = True
        try:
            self.overlay.begin_passthrough()   # ungrab + empty region (GTK)
            self.display.sync()                # XSync: region + ungrab applied
            for _ in range(abs(step)):
                self.display.xtest_fake_input(Xlib.X.ButtonPress, button)
                self.display.xtest_fake_input(Xlib.X.ButtonRelease, button)
                dbg("inject button %d" % button)
            self.display.sync()                # clicks processed before regrab
        finally:
            self.overlay.end_passthrough()     # restore region + re-grab
            self._busy = False
            self._last_inject_s = time.monotonic()
        return True

    def query_pointer(self):
        """Return (root_x, root_y, button1_down) for the current pointer."""
        q = self.display.screen().root.query_pointer()
        return q.root_x, q.root_y, bool(q.mask & Xlib.X.Button1Mask)

    def shutdown(self):
        if self._flush_id is not None:
            GLib.source_remove(self._flush_id)
            self._flush_id = None
        self._busy = False
