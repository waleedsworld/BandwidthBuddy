"""Configuration for BandwidthBuddy.

Everything here can be tuned without touching the app logic. Values fall back to
sensible defaults but can be overridden with environment variables, so you can
tweak behaviour without editing code:

    BB_ALERT_MB=8 BB_REFRESH_SECONDS=5 python -m bandwidthbuddy
"""

from __future__ import annotations

import os

# --- Process grouping -------------------------------------------------------
# Substring matches (case-insensitive) that sort noisy processes into friendly
# buckets in the menu. Add your own apps freely.
BROWSERS = ["Google Chrome", "Google Chrome H", "com.apple.WebKi", "Arc", "Safari", "zen", "firefox"]
PROGRAMMING_IDE = ["Trae", "Postman", "GitHub Desktop", "Pieces OS", "postgres", "Code", "node", "docker"]
EXTRAS = ["Spotify", "Discord", "WhatsApp", "Electron", "ChatGPT", "ChatGPTHelper", "zoom.us", "Slack"]
SYSTEM = [
    "mDNSResponder", "apsd", "WeatherWidget", "manager", "identityservice",
    "netbiosd", "cloudflared", "rapportd", "com.apple.geod", "kernel_task",
    "launchd", "syslogd", "airportd", "nsurlsessiond",
]

GROUPS = {
    "Browser": BROWSERS,
    "Programming & IDE": PROGRAMMING_IDE,
    "Extras": EXTRAS,
    "System": SYSTEM,
}

UNKNOWN_GROUP = "Unknown"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ[name])
    except (KeyError, ValueError):
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ[name])
    except (KeyError, ValueError):
        return default


# --- Thresholds & timing ----------------------------------------------------
# MB of *new* traffic (per refresh window) before a notification fires.
ALERT_MB_THRESHOLD = _env_float("BB_ALERT_MB", 4.0)
# MB of new traffic that flips a usage bar from green to red.
RED_BAR_THRESHOLD_MB = _env_float("BB_RED_BAR_MB", 0.5)
# How often (seconds) the menu refreshes its numbers.
REFRESH_SECONDS = _env_int("BB_REFRESH_SECONDS", 10)
# How many apps show in the "Top consumers" quick list.
TOP_N = _env_int("BB_TOP_N", 5)

# --- Logging ----------------------------------------------------------------
# When enabled, each refresh appends a CSV row to this file so you can chart
# your usage later. Set BB_LOG=0 to disable.
LOG_ENABLED = os.environ.get("BB_LOG", "1") not in ("0", "false", "no")
LOG_PATH = os.path.expanduser(os.environ.get("BB_LOG_PATH", "~/.bandwidthbuddy/usage.csv"))
