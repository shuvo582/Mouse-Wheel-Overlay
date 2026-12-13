"""XTest-based wheel injection."""
import Xlib.display
import Xlib.X


class InputRouter:
    """Injects synthetic wheel scroll events via XTest (buttons 4/5)."""

    def __init__(self):
        self.display = Xlib.display.Display()

    def scroll(self, clicks):
        """Scroll up (clicks>0) or down (clicks<0) by wheel clicks."""
        clicks = int(clicks)
        if clicks == 0:
            return
        button = 4 if clicks > 0 else 5
        for _ in range(abs(clicks)):
            self.display.xtest_fake_input(Xlib.X.ButtonPress, button)
            self.display.xtest_fake_input(Xlib.X.ButtonRelease, button)
        self.display.flush()
