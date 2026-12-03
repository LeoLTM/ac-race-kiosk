"""The in-game window. Renders a controller.Screen with AC's app UI API.

All calls must happen on AC's main thread (acMain / acUpdate / click listeners). The ac module is passed
in rather than imported, so the layout code can be exercised with a fake outside the game.
"""

from racekiosk_lib import controller

# Background color per screen kind (r, g, b)
BACKGROUNDS = {
    controller.OFFLINE: (0.25, 0.25, 0.25),
    controller.DISABLED: (0.25, 0.25, 0.25),
    controller.IDLE: (0.05, 0.28, 0.12),
    controller.CALLED: (0.80, 0.50, 0.04),
    controller.RACING: (0.06, 0.06, 0.10),
    controller.TIME_UP: (0.55, 0.08, 0.08),
    controller.FULLSCREEN: (0.0, 0.0, 0.0),
}

TEXT_COLORS = {
    "normal": (1.0, 1.0, 1.0, 1.0),
    "good": (0.35, 1.0, 0.45, 1.0),
    "warn": (1.0, 0.75, 0.2, 1.0),
    "critical": (1.0, 0.3, 0.3, 1.0),
    "error": (1.0, 0.45, 0.45, 1.0),
}

BUTTON_COLORS = {
    "start": (0.1, 0.6, 0.15),
    "skip": (0.35, 0.35, 0.35),
    "end": (0.65, 0.1, 0.1),
}

# Window layouts at scale 1.0. Labels with "center" alignment are positioned by their center x.
LARGE = {
    "size": (620, 240),
    "banner": (310, 6, 14, "center"),
    "title": (310, 34, 40, "center"),
    "subtitle": (310, 94, 22, "center"),
    "detail": (310, 128, 16, "center"),
    "timer": None,
    "buttons": {"start": (30, 168, 360, 54), "skip": (410, 168, 180, 54)},
    "button_font": 26,
}

COMPACT = {
    "size": (480, 150),
    "banner": (240, 4, 13, "center"),
    "title": (16, 22, 28, "left"),
    "subtitle": (16, 70, 18, "left"),
    "detail": (16, 102, 16, "left"),
    "timer": (464, 14, 46, "right"),
    "buttons": {"end": (320, 100, 144, 38)},
    "button_font": 16,
}

LABELS = ("banner", "title", "subtitle", "detail", "timer")


def fullscreen_layout(width, height):
    """Covers the whole screen (in screen pixels, not scaled by ui.scale) with the message in the middle."""
    cx, cy = width // 2, height // 2
    return {
        "size": (width, height),
        "absolute": True,
        "banner": (cx, 20, 20, "center"),
        "title": (cx, cy - 190, 96, "center"),
        "subtitle": (cx, cy - 50, 40, "center"),
        "detail": (cx, cy + 20, 32, "center"),
        "timer": None,
        "buttons": {"start": (cx - 290, cy + 110, 360, 70), "skip": (cx + 90, cy + 110, 200, 70)},
        "button_font": 30,
    }


class KioskWindow(object):
    def __init__(self, ac, title, scale, opacity, on_button, screen_size=(1920, 1080)):
        self._ac = ac
        self._scale = scale
        self._opacity = opacity
        self._on_button = on_button
        self._last_key = None
        self._layout = None
        self._background = BACKGROUNDS[controller.OFFLINE]
        self._fullscreen = fullscreen_layout(*screen_size)
        # Where the driver-facing window was before it went full screen
        self._saved_position = None

        self._app = ac.newApp(title)
        ac.setTitle(self._app, "")
        ac.setIconPosition(self._app, 0, -10000)
        ac.drawBorder(self._app, 0)
        ac.addRenderCallback(self._app, self._on_render)

        self._labels = {}
        for name in LABELS:
            self._labels[name] = ac.addLabel(self._app, "")

        self._buttons = {}
        # Keep references to the listener closures for as long as the window exists
        self._listeners = {}
        for button_id in BUTTON_COLORS:
            button = ac.addButton(self._app, "")
            listener = self._make_listener(button_id)
            ac.addOnClickedListener(button, listener)
            ac.drawBorder(button, 0)
            ac.setBackgroundOpacity(button, 1.0)
            ac.setBackgroundColor(button, *BUTTON_COLORS[button_id])
            ac.setFontAlignment(button, "center")
            self._buttons[button_id] = button
            self._listeners[button_id] = listener

    def render(self, screen):
        if screen.key() == self._last_key:
            return
        self._last_key = screen.key()

        ac = self._ac
        if screen.kind == controller.FULLSCREEN:
            layout = self._fullscreen
        else:
            layout = COMPACT if screen.kind == controller.RACING else LARGE
        if layout is not self._layout:
            self._move_for(layout)
            self._apply_layout(layout)

        self._background = BACKGROUNDS.get(screen.kind, BACKGROUNDS[controller.OFFLINE])
        ac.setBackgroundColor(self._app, *self._background)

        self._set_label("banner", screen.banner, "error")
        self._set_label("title", screen.title, "normal")
        self._set_label("subtitle", screen.subtitle, "normal")
        self._set_label("detail", screen.detail, screen.detail_level)
        self._set_label("timer", screen.timer if layout["timer"] else "", screen.timer_level)

        shown = dict(screen.buttons)
        for button_id, button in self._buttons.items():
            visible = button_id in shown and button_id in layout["buttons"]
            ac.setVisible(button, 1 if visible else 0)
            if visible:
                ac.setText(button, shown[button_id])

    def restore_position(self):
        """Puts the window back where it was before it went full screen (AC saves it on exit)."""
        if self._saved_position is not None:
            self._ac.setPosition(self._app, *self._saved_position)
            self._saved_position = None

    def _move_for(self, layout):
        if layout is self._fullscreen:
            try:
                x, y = self._ac.getPosition(self._app)
                self._saved_position = (int(x), int(y))
            except Exception:
                self._saved_position = None
            self._ac.setPosition(self._app, 0, 0)
        else:
            self.restore_position()

    def _apply_layout(self, layout):
        ac = self._ac
        self._layout = layout
        px = (lambda value: int(value)) if layout.get("absolute") else self._px
        width, height = layout["size"]
        ac.setSize(self._app, px(width), px(height))

        for name in LABELS:
            spec = layout[name]
            label = self._labels[name]
            if spec is None:
                ac.setVisible(label, 0)
                continue
            x, y, font_size, alignment = spec
            ac.setVisible(label, 1)
            ac.setPosition(label, px(x), px(y))
            ac.setFontSize(label, px(font_size))
            ac.setFontAlignment(label, alignment)

        for button_id, (x, y, w, h) in layout["buttons"].items():
            button = self._buttons[button_id]
            ac.setPosition(button, px(x), px(y))
            ac.setSize(button, px(w), px(h))
            ac.setFontSize(button, px(layout["button_font"]))

    def _set_label(self, name, text, level):
        label = self._labels[name]
        self._ac.setText(label, text)
        self._ac.setFontColor(label, *TEXT_COLORS.get(level, TEXT_COLORS["normal"]))

    def _on_render(self, delta_t):
        # AC resets the background when the mouse hovers the window, so re-apply it every frame
        self._ac.setBackgroundColor(self._app, *self._background)
        if self._layout is self._fullscreen:
            # Pinned to the corner so it can't be dragged away. AC draws no background at this size, so the
            # text floats over the game
            self._ac.setBackgroundOpacity(self._app, 1.0)
            self._ac.setPosition(self._app, 0, 0)
        else:
            self._ac.setBackgroundOpacity(self._app, self._opacity)

    def _make_listener(self, button_id):
        def on_click(*args):
            self._on_button(button_id)

        return on_click

    def _px(self, value):
        return int(round(value * self._scale))
