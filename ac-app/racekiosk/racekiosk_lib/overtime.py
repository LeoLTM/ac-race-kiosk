"""Gets a driver off the track once nobody has a running session on this rig.

That's mostly a driver who ignores the time limit, but also someone driving an idle rig. Escalates in steps:

1. Right away: while the car moves outside the pit lane, a "TIME'S UP" banner fills the whole screen. It
   clears as soon as the car stops, so the pause menu (ESC > Back to pits) stays usable.
2. After `pit_after` seconds, only on AssettoServer: the app sends the car to the pits with the server's
   /pit admin command, and again every PIT_RETRY_SECONDS while it is still out. The login and the pit
   command are sent CHAT_GAP_SECONDS apart: sent in the same frame, only the login arrives.

Everything resets once the car is in the pit lane or a new session starts. Holds no AC imports so it can be
tested on a desktop Python.
"""

# Server types (settings.ini [overtime] server)
SINGLEPLAYER = "singleplayer"
ACSERVER = "acserver"
ASSETTOSERVER = "assettoserver"
SERVER_TYPES = (SINGLEPLAYER, ACSERVER, ASSETTOSERVER)

# The car counts as moving above this speed
MOVING_KMH = 5.0
# ... and as driving until it has stood still this long (keeps the banner from flickering at low speed)
DRIVING_HOLD_SECONDS = 3.0
# Resend the pit command while the car is still out after this long
PIT_RETRY_SECONDS = 30.0
# Pause between two chat lines
CHAT_GAP_SECONDS = 1.0


def pit_commands(server_type, admin_password, command_template, driver_name):
    """Chat lines that send this car to the pits, or [] when this setup can't do it."""
    if server_type != ASSETTOSERVER or not admin_password or not command_template:
        return []
    return ["/admin " + admin_password, command_template.replace("{driver}", driver_name)]


class OvertimeGuard(object):
    def __init__(self, pit_after=0, pit_commands=None):
        self._pit_after = pit_after
        self._pit_commands = list(pit_commands or [])

        self._last_moving_at = None
        self._since = None
        self._next_pit_at = None
        self._pit_step = 0  # index of the next chat line in _pit_commands
        # Reported to the kiosk server: the car is out on track (it holds the next call's no-show countdown)
        self.driving = False

    @property
    def can_pit(self):
        return bool(self._pit_commands) and self._pit_after > 0

    def update(self, now, sample, allowed):
        """Feeds a car sample (None while AC isn't live). `allowed`: someone may drive right now.

        Returns the chat lines to send this frame (at most one).
        """
        if sample is None:
            return []

        out_on_track = not sample.in_pitlane
        if out_on_track and sample.speed_kmh > MOVING_KMH:
            self._last_moving_at = now
        self.driving = (out_on_track and self._last_moving_at is not None
                        and now - self._last_moving_at <= DRIVING_HOLD_SECONDS)

        if allowed or not out_on_track:
            self._since = None
            self._next_pit_at = None
            self._pit_step = 0
            return []

        if self._since is None:
            self._since = now
            self._next_pit_at = now + self._pit_after if self.can_pit else None

        if self._next_pit_at is not None and now >= self._next_pit_at:
            line = self._pit_commands[self._pit_step]
            self._pit_step = (self._pit_step + 1) % len(self._pit_commands)
            self._next_pit_at = now + (CHAT_GAP_SECONDS if self._pit_step else PIT_RETRY_SECONDS)
            return [line]
        return []

    def active(self):
        """The car is out without a session (the escalation is running)."""
        return self._since is not None

    def fullscreen(self):
        """Show the full-screen banner: out without a session and still driving."""
        return self.active() and self.driving

    def seconds_to_pit(self, now):
        if self._next_pit_at is None:
            return None
        return max(0.0, self._next_pit_at - now)
