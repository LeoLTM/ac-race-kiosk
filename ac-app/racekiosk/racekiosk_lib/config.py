"""Settings for the app, read from settings.ini next to racekiosk.py."""

import configparser
import os
import shutil

from racekiosk_lib.overtime import SERVER_TYPES, SINGLEPLAYER


class Settings(object):
    def __init__(self, parser):
        self.backend_url = parser.get("kiosk", "backend_url", fallback="http://localhost:8080").rstrip("/")
        self.rig_id = parser.getint("kiosk", "rig_id", fallback=1)
        self.kiosk_key = parser.get("kiosk", "kiosk_key", fallback="")
        self.poll_interval = parser.getfloat("kiosk", "poll_interval", fallback=1.0)
        self.request_timeout = parser.getfloat("kiosk", "request_timeout", fallback=2.0)
        self.min_lap_ms = parser.getint("laps", "min_lap_ms", fallback=20000)
        self.ui_scale = parser.getfloat("ui", "scale", fallback=1.0)
        self.ui_opacity = parser.getfloat("ui", "opacity", fallback=0.85)
        self.screen_width = parser.getint("ui", "screen_width", fallback=0)
        self.screen_height = parser.getint("ui", "screen_height", fallback=0)

        self.server_type = parser.get("overtime", "server", fallback=SINGLEPLAYER).strip().lower()
        if self.server_type not in SERVER_TYPES:
            self.server_type = SINGLEPLAYER
        self.pit_after = parser.getfloat("overtime", "pit_after", fallback=40.0)
        self.admin_password = parser.get("overtime", "admin_password", fallback="")
        self.pit_command = parser.get("overtime", "pit_command", fallback='/pit "{driver}"')


def load_settings(app_dir):
    """Reads settings.ini, creating it from settings_defaults.ini on first start."""
    defaults_path = os.path.join(app_dir, "settings_defaults.ini")
    path = os.path.join(app_dir, "settings.ini")

    if not os.path.exists(path) and os.path.exists(defaults_path):
        shutil.copyfile(defaults_path, path)

    # No interpolation: passwords may contain "%"
    parser = configparser.ConfigParser(inline_comment_prefixes=(";", "#"), interpolation=None)
    parser.read([defaults_path, path])
    return Settings(parser)
