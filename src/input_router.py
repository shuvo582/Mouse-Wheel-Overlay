"""XTest-based scroll injection and input routing."""
import Xlib.display
import Xlib.X
import Xlib.ext.xtest


class InputRouter:
    """Injects synthetic wheel scroll events into the focused context."""

    def __init__(self):
        self.display = Xlib.display.Display()

    def scroll(self, clicks):
        """Scroll up (clicks>0) or down (clicks<0) by button4/5 presses."""
        button = 4 if clicks > 0 else 5
        for _ in range(abs(int(clicks))):
            self.display.xtest_fake_input(
                Xlib.X.ButtonPress, button)
            self.display.xtest_fake_input(
                Xlib.X.ButtonRelease, button)
        self.display.flush()

    def handle_scroll_delta(self, dy, multiplier=1.0):
        """Convert a smooth scroll delta to wheel clicks."""
        return int(dy * multiplier)

    def pen_delta_to_clicks(self, dy, sensitivity=1.0):
        """Convert pen drag delta to wheel clicks (integer steps)."""
        return int(round(dy / 10.0 * sensitivity))
