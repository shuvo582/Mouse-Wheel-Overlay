"""Configuration management for Mouse Wheel Overlay."""
import json
import os

CONFIG_DIR = os.path.expanduser("~/.config/mouse-wheel-overlay")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

DEFAULTS = {
    "wheel_size": 120,
    "position": [1400, 700],
    "scroll_multiplier": 1.0,
    "tablet_scroll_sensitivity": 1.0,
    "opacity": 0.85,
    "theme": "dark",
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

    def get(self, key):
        return self._data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def reload(self):
        self.load()

    def __getitem__(self, key):
        return self.get(key)
