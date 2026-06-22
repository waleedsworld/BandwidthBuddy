"""Pure, side-effect-free parsing & formatting helpers.

These are deliberately kept away from ``rumps`` / macOS so they can be unit
tested on any machine (see ``tests/test_parsing.py``). The menu-bar app in
``app.py`` is a thin shell around this logic.
"""

from __future__ import annotations

import re
from operator import itemgetter
from typing import Dict, List

BYTES_PER_MB = 1_048_576
_PID_SUFFIX = re.compile(r"\.\d+$")


def strip_pid(name: str) -> str:
    """``nettop`` reports processes as ``name.pid`` (e.g. ``Spotify.5821``).

    We only care about the human name, so trim the trailing ``.<pid>``.
    """
    return _PID_SUFFIX.sub("", name).strip()


def human_readable(num_bytes: float) -> str:
    """Format a byte count as a friendly string (B / KB / MB / GB)."""
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def classify_process(name: str, groups: Dict[str, List[str]], unknown: str = "Unknown") -> str:
    """Sort a process name into one of the configured groups (or *unknown*)."""
    lowered = name.lower()
    for group_name, apps in groups.items():
        for app in apps:
            if app.lower() in lowered:
                return group_name
    return unknown


def parse_nettop_output(output: str, groups: Dict[str, List[str]], unknown: str = "Unknown") -> List[dict]:
    """Turn raw ``nettop -P -L 1 -x`` CSV text into sorted usage records.

    Each record is ``{"process", "bytes_in", "bytes_out", "total", "group"}``.
    The header row is skipped, rows with zero traffic are dropped, and the
    result is sorted by total bytes (descending). Malformed rows are ignored
    rather than crashing the monitor.
    """
    records: List[dict] = []
    if not output:
        return records

    for line in output.splitlines()[1:]:  # skip header
        parts = line.split(",")
        if len(parts) < 6:
            continue

        process = strip_pid(parts[1])
        if not process:
            continue

        try:
            bytes_in = int(parts[4] or 0)
            bytes_out = int(parts[5] or 0)
        except ValueError:
            continue

        total = bytes_in + bytes_out
        if total <= 0:
            continue

        records.append({
            "process": process,
            "bytes_in": bytes_in,
            "bytes_out": bytes_out,
            "total": total,
            "group": classify_process(process, groups, unknown),
        })

    records.sort(key=itemgetter("total"), reverse=True)
    return records


def usage_bar(mb_used: float, max_mb: float, red_threshold_mb: float, bar_length: int = 10) -> str:
    """Render a little emoji progress bar for a process's usage."""
    if max_mb <= 0:
        return ""
    filled = min(int((mb_used / max_mb) * bar_length), bar_length)
    filled = max(filled, 0)
    block = "🟥" if mb_used > red_threshold_mb else "🟩"
    return block * filled + "⬜" * (bar_length - filled)


def bytes_to_mb(num_bytes: float) -> float:
    """Convert bytes to megabytes, rounded to 2 dp."""
    return round(num_bytes / BYTES_PER_MB, 2)


def summarize_by_group(records: List[dict], usage_key: str = "delta") -> List[dict]:
    """Roll the current window's per-process usage up into per-group totals.

    Takes the live records produced during a refresh (each carrying a ``group``
    and a numeric usage figure under ``usage_key`` — MB, by default) and returns
    ``[{"group", "mb"}, ...]`` sorted by ``mb`` descending. Groups that saw no
    traffic this window are dropped, so the caller can show a clean at-a-glance
    "who's using what" breakdown. Pure and macOS-free, so it's unit tested.
    """
    totals: Dict[str, float] = {}
    for item in records:
        used = float(item.get(usage_key, 0) or 0)
        if used <= 0:
            continue
        group = item.get("group") or "Unknown"
        totals[group] = totals.get(group, 0.0) + used

    summary = [{"group": group, "mb": round(mb, 2)} for group, mb in totals.items()]
    summary.sort(key=itemgetter("mb"), reverse=True)
    return summary


def summarize_log(rows, top_n: int = 5, on_date: str = None) -> List[dict]:
    """Aggregate CSV usage-log rows into a "top talkers" leaderboard.

    ``rows`` is any iterable of mappings with ``timestamp``, ``process``,
    ``group`` and ``mb`` keys — exactly what ``csv.DictReader`` yields from the
    ``~/.bandwidthbuddy/usage.csv`` file the app writes each refresh. Usage is
    summed per process across every row, and the ``top_n`` heaviest come back as
    ``[{"process", "group", "mb"}, ...]`` sorted descending.

    Pass ``on_date`` as a ``YYYY-MM-DD`` string to count only rows whose ISO
    ``timestamp`` falls on that day (handy for a "today so far" digest). Rows
    with unparseable ``mb`` values are skipped rather than crashing the report.
    """
    totals: Dict[str, float] = {}
    groups: Dict[str, str] = {}
    for row in rows:
        timestamp = (row.get("timestamp") or "")
        if on_date and not timestamp.startswith(on_date):
            continue
        process = (row.get("process") or "").strip()
        if not process:
            continue
        try:
            mb = float(row.get("mb") or 0)
        except (TypeError, ValueError):
            continue
        if mb <= 0:
            continue
        totals[process] = totals.get(process, 0.0) + mb
        groups[process] = row.get("group") or "Unknown"

    summary = [
        {"process": process, "group": groups[process], "mb": round(mb, 2)}
        for process, mb in totals.items()
    ]
    summary.sort(key=itemgetter("mb"), reverse=True)
    return summary[: max(top_n, 0)]
