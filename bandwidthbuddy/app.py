"""BandwidthBuddy — a friendly macOS menu-bar network monitor.

Watches per-application network usage via macOS's built-in ``nettop``, groups
noisy processes into readable buckets, warns you when something goes on a
bandwidth bender, and lets you kill the culprit right from the menu bar.
"""

from __future__ import annotations

import csv
import datetime as _dt
import os
import subprocess

import rumps

from . import config
from .parsing import (
    bytes_to_mb,
    human_readable,
    parse_nettop_output,
    summarize_by_group,
    summarize_log,
    usage_bar,
)

APP_NAME = "BandwidthBuddy"


def fetch_nettop() -> str:
    """Run ``nettop`` once and return its raw CSV output (empty on failure)."""
    try:
        proc = subprocess.Popen(
            ["nettop", "-P", "-L", "1", "-x"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            output, _ = proc.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            output, _ = proc.communicate()
        return output or ""
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[BandwidthBuddy] error running nettop: {exc}")
        return ""


class BandwidthBuddyApp(rumps.App):
    def __init__(self):
        super().__init__(APP_NAME, icon=None, menu=["Loading…"])
        self.previous_data: dict[str, int] = {}
        self.alert_threshold = config.ALERT_MB_THRESHOLD
        self.paused = False
        self._ensure_log()
        self.timer = rumps.Timer(self.refresh_menu, config.REFRESH_SECONDS)
        self.timer.start()
        self.refresh_menu()

    # -- logging -------------------------------------------------------------
    def _ensure_log(self) -> None:
        if not config.LOG_ENABLED:
            return
        try:
            os.makedirs(os.path.dirname(config.LOG_PATH), exist_ok=True)
            if not os.path.exists(config.LOG_PATH):
                with open(config.LOG_PATH, "w", newline="") as fh:
                    csv.writer(fh).writerow(["timestamp", "process", "group", "mb"])
        except OSError as exc:  # pragma: no cover - defensive
            print(f"[BandwidthBuddy] could not open log: {exc}")

    def _read_log_digest(self, top_n: int, on_date: str = None) -> list[dict]:
        """Aggregate the CSV usage log into a "top talkers" leaderboard.

        Reads the same file ``_log_usage`` writes and hands the rows to the pure
        ``summarize_log`` helper. Returns an empty list if logging is off or the
        file isn't there yet, so the menu builder can just skip the section.
        """
        if not config.LOG_ENABLED or not os.path.exists(config.LOG_PATH):
            return []
        try:
            with open(config.LOG_PATH, newline="") as fh:
                rows = list(csv.DictReader(fh))
        except OSError:  # pragma: no cover - defensive
            return []
        return summarize_log(rows, top_n=top_n, on_date=on_date)

    def _log_usage(self, live_usage: list[dict]) -> None:
        if not config.LOG_ENABLED or not live_usage:
            return
        try:
            now = _dt.datetime.now().isoformat(timespec="seconds")
            with open(config.LOG_PATH, "a", newline="") as fh:
                writer = csv.writer(fh)
                for item in live_usage[: config.TOP_N]:
                    if item["delta"] > 0:
                        writer.writerow([now, item["process"], item["group"], item["delta"]])
        except OSError:  # pragma: no cover - defensive
            pass

    # -- core loop -----------------------------------------------------------
    def refresh_menu(self, _=None):
        if self.paused:
            return

        processes = parse_nettop_output(fetch_nettop(), config.GROUPS, config.UNKNOWN_GROUP)

        live_usage = []
        window_total = 0
        for item in processes:
            current_total = item["total"]
            name = item["process"]
            prev_total = self.previous_data.get(name, current_total)
            delta = max(current_total - prev_total, 0)
            self.previous_data[name] = current_total
            item["delta"] = bytes_to_mb(delta)
            window_total += delta
            live_usage.append(item)

        live_usage.sort(key=lambda x: x["delta"], reverse=True)
        max_mb = live_usage[0]["delta"] if live_usage else 1
        self._log_usage(live_usage)

        # Show live throughput right in the menu-bar title.
        self.title = f"{APP_NAME}  ▾ {human_readable(window_total)}"

        # Alerts for the heavy hitters.
        for item in live_usage:
            if item["delta"] > self.alert_threshold:
                rumps.notification("High Usage Alert", f"{item['process']} used {item['delta']} MB", "")

        self._rebuild_menu(live_usage, max_mb)

    def _rebuild_menu(self, live_usage: list[dict], max_mb: float) -> None:
        self.menu.clear()
        self.menu.add(rumps.MenuItem("Restart (Close Windows + Kill Apps)", callback=self.restart_all_apps))
        pause_label = "▶︎ Resume Monitoring" if self.paused else "⏸ Pause Monitoring"
        self.menu.add(rumps.MenuItem(pause_label, callback=self.toggle_pause))
        self.menu.add(rumps.MenuItem(f"⚙︎ Alert Threshold… ({self.alert_threshold:g} MB)", callback=self.set_threshold))
        self.menu.add(None)

        # Top consumers.
        self.menu.add(f"Top {config.TOP_N} Consumers")
        for item in live_usage[: config.TOP_N]:
            self.menu[f"Top {config.TOP_N} Consumers"].add(self._process_item(item, max_mb))
        self.menu.add(None)

        # Grouped view.
        grouped: dict[str, list[dict]] = {name: [] for name in config.GROUPS}
        grouped[config.UNKNOWN_GROUP] = []
        for data in live_usage:
            grouped.setdefault(data["group"], []).append(data)

        for group_name, items in grouped.items():
            if not items:
                continue
            group_menu = rumps.MenuItem(group_name)
            for item in items:
                group_menu.add(self._process_item(item, max_mb))
            self.menu.add(group_menu)

        # Per-group totals for this window — a quick "who's using what" summary.
        group_totals = summarize_by_group(live_usage)
        if group_totals:
            self.menu.add(None)
            totals_menu = rumps.MenuItem("📊 Group Totals (this window)")
            for row in group_totals:
                totals_menu.add(rumps.MenuItem(f"{row['group']}: {row['mb']} MB"))
            self.menu.add(totals_menu)

        # Today's heaviest talkers, rolled up from the CSV usage log.
        today = _dt.date.today().isoformat()
        top_talkers = self._read_log_digest(config.TOP_N, on_date=today)
        if top_talkers:
            talkers_menu = rumps.MenuItem("📈 Today's Top Talkers")
            for row in top_talkers:
                talkers_menu.add(rumps.MenuItem(f"{row['process']}: {row['mb']} MB"))
            self.menu.add(talkers_menu)

        self.menu.add(None)
        self.menu.add(rumps.MenuItem("Quit", callback=rumps.quit_application))

    def _process_item(self, item: dict, max_mb: float) -> rumps.MenuItem:
        bar = usage_bar(item["delta"], max_mb, config.RED_BAR_THRESHOLD_MB)
        menu_item = rumps.MenuItem(f"{item['process']} {bar} ({item['delta']} MB)")
        menu_item.add(rumps.MenuItem("Kill Process", callback=self._kill(item["process"])))
        menu_item.add(rumps.MenuItem("Super Kill (sudo)", callback=self._super_kill(item["process"])))
        return menu_item

    # -- actions -------------------------------------------------------------
    def toggle_pause(self, _):
        self.paused = not self.paused
        if not self.paused:
            self.refresh_menu()
        else:
            self.title = f"{APP_NAME}  ⏸"

    def set_threshold(self, _):
        window = rumps.Window(
            message="Notify me when an app uses more than this many MB per refresh:",
            title="Alert Threshold",
            default_text=f"{self.alert_threshold:g}",
            ok="Save",
            cancel="Cancel",
            dimensions=(120, 22),
        )
        response = window.run()
        if response.clicked:
            try:
                self.alert_threshold = max(float(response.text.strip()), 0.0)
                self.refresh_menu()
            except ValueError:
                rumps.alert("Hmm", "Please enter a number, e.g. 4 or 8.5")

    def _kill(self, process_name: str):
        def kill_process(_):
            os.system(f"pkill -f '{process_name}'")
            rumps.notification("Killed", f"Killed process: {process_name}", "")
            self.refresh_menu()
        return kill_process

    def _super_kill(self, process_name: str):
        def super_kill_process(_):
            rumps.alert("Super Kill", "Trying to force-kill with sudo…")
            os.system(f"sudo pkill -9 -f '{process_name}'")
            rumps.notification("Super Killed", f"Force killed: {process_name}", "")
            self.refresh_menu()
        return super_kill_process

    def restart_all_apps(self, _):
        confirm = rumps.alert(
            "Are you sure?",
            "This closes all Finder windows and kills Finder, Dock, SystemUIServer, "
            "browsers and common apps.",
            ok="Yes", cancel="No",
        )
        if confirm == 1:
            os.system("osascript -e 'tell application \"Finder\" to close every window'")
            os.system("killall Finder Dock SystemUIServer")
            os.system("killall -9 'Google Chrome' 'Spotify' 'WhatsApp' 'Postman' 'Discord' 'Electron' 'Arc' 'zoom.us'")


def main():
    BandwidthBuddyApp().run()


if __name__ == "__main__":
    main()
