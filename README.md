# Mouse Wheel Overlay

An always-on-top virtual mouse wheel overlay for **X11/Linux**, designed for
graphics-tablet users: a visible wheel widget that swings as it scrolls and
injects real wheel events into whatever window is under the cursor.

## Features
- Visible wheel that visually swings forward/back as it scrolls
- Scroll over the widget with the mouse **or** press-and-drag with a tablet pen
- Configurable scroll speed, size and position
- Toggle via a pinned taskbar indicator icon (left-click)

## Requirements
- Linux with an **X11** session
- Python 3.10+
- `python3-gi` (PyGObject, GTK3), `python3-xlib`, `xdotool` (optional fallback)
- A desktop tray/indicator area (for the toggle icon)

Debian/Ubuntu:
```bash
sudo apt install python3-gi gir1.2-gtk-3.0 python3-xlib gir1.2-ayatanaappindicator3-0.1 xdotool
```

## Usage
```bash
./run.sh            # or: python3 main.py
```

Left-click the taskbar icon to show/hide the overlay; right-click for the menu.

## Configuration
`~/.config/mouse-wheel-overlay/config.json` (created on first run):
```json
{
"size": 150,
"x_percent": 96,
"y_percent": 55,
"speed": 1.6,
"glide": 0.93,
"invert": false,
"theme": "dark"
}
```

## Project layout
```
main.py              entry point
src/overlay.py       overlay window + wheel rendering
src/wheel_widget.py  custom wheel drawing
src/input_router.py rate-limited XTest injection (Shape-trick input passthrough)
src/taskbar_icon.py indicator icon (toggle + menu)
src/settings_window.py settings dialog
src/config.py JSON config with live reload
```

## Debian package
```bash
./build_deb.sh
sudo dpkg -i build/mouse-wheel-overlay_1.0.2_all.deb
```

