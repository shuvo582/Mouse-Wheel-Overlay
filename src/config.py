"""Configuration management for Mouse Wheel Overlay."""
import json
import os

CONFIG_DIR = os.path.expanduser("~/.config/mouse-wheel-overlay")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

DEFAULTS = {
    "size": 150,                    # vertical length of the wheel, px
    "x_percent": 96,                # position across screen, 0-100
    "y_percent": 55,                # position down screen, 0-100
    "speed": 1.6,                   # drag px -> scroll px multiplier
    "glide": 0.93,                  # flick momentum retention, 0-0.98
    "invert": False,                # reverse scroll direction
    "theme": "dark",                # dark | light
}


class Config:
    """Loads, saves and live-reloads the JSON config."""

    def __init__(self):
        self._data = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(CONFIG_PATH, "r") as f:
                loaded = json.load(f)
        except (OSError, json.JSONDecodeError):
            loaded = {}
        self._data = {**DEFAULTS, **loaded}

    def save(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w") as f:
            json.dump(self._data, f, indent=2)

    def get(self, key, default=None):
        if key in self._data:
            return self._data.get(key)
        return DEFAULTS.get(key, default)

    def set(self, key, value, save=True):
        self._data[key] = value
        if save:
            self.save()

    def reload(self):
        self.load()

    def __getitem__(self, key):
        return self.get(key)
