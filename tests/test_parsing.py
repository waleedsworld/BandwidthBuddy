"""Unit tests for the pure parsing/formatting layer.

These run anywhere (no macOS or rumps required) — that's the whole point of
keeping the logic in ``bandwidthbuddy.parsing``.
"""

from bandwidthbuddy.config import GROUPS
from bandwidthbuddy.parsing import (
    bytes_to_mb,
    classify_process,
    human_readable,
    parse_nettop_output,
    strip_pid,
    summarize_by_group,
    summarize_log,
    usage_bar,
)

# A realistic nettop -P -L 1 -x sample (header + rows).
SAMPLE = (
    "time,,interface,state,bytes_in,bytes_out,rx_dupe,rx_ooo\n"
    "11:12:07.9,Google Chrome.5821,,,2000000,1000000,0,0\n"
    "11:12:07.9,Spotify.4410,,,500000,10000,0,0\n"
    "11:12:07.9,mDNSResponder.445,,,100,50,0,0\n"
    "11:12:07.9,launchd.1,,,0,0,0,0\n"          # zero traffic -> dropped
    "11:12:07.9,broken-row-no-commas\n"          # malformed -> ignored
    "11:12:07.9,SomeRandomApp.99,,,42,8,0,0\n"
)


def test_strip_pid():
    assert strip_pid("Spotify.4410") == "Spotify"
    assert strip_pid("Google Chrome.5821") == "Google Chrome"
    assert strip_pid("kernel_task.0") == "kernel_task"
    assert strip_pid("NoPidHere") == "NoPidHere"


def test_human_readable():
    assert human_readable(512) == "512 B"
    assert human_readable(2048) == "2.0 KB"
    assert human_readable(1_048_576) == "1.0 MB"
    assert human_readable(1_610_612_736) == "1.5 GB"


def test_bytes_to_mb():
    assert bytes_to_mb(1_048_576) == 1.0
    assert bytes_to_mb(524288) == 0.5


def test_classify_process():
    assert classify_process("Google Chrome", GROUPS) == "Browser"
    assert classify_process("Spotify", GROUPS) == "Extras"
    assert classify_process("mDNSResponder", GROUPS) == "System"
    assert classify_process("TotallyNovelApp", GROUPS) == "Unknown"


def test_parse_sorts_and_filters():
    records = parse_nettop_output(SAMPLE, GROUPS)
    # zero-traffic launchd and the malformed row are gone.
    names = [r["process"] for r in records]
    assert "launchd" not in names
    assert names[0] == "Google Chrome"  # highest total first
    assert records[0]["total"] == 3_000_000
    # pids are stripped and groups assigned.
    assert records[0]["group"] == "Browser"
    assert any(r["process"] == "SomeRandomApp" and r["group"] == "Unknown" for r in records)


def test_parse_empty():
    assert parse_nettop_output("", GROUPS) == []
    assert parse_nettop_output("only,a,header,row,here,now", GROUPS) == []


def test_usage_bar():
    assert usage_bar(0, 10, 0.5) == "⬜" * 10
    full = usage_bar(10, 10, 0.5)
    assert len(full.replace("🟥", "x").replace("🟩", "x").replace("⬜", ".")) == 10
    # red above threshold, green below (small scale so a block actually fills).
    assert usage_bar(5, 10, 0.5).startswith("🟥")
    assert usage_bar(0.4, 1, 0.5).startswith("🟩")
    assert usage_bar(5, 0, 0.5) == ""  # guard against div-by-zero


def test_summarize_by_group():
    records = [
        {"process": "Google Chrome", "group": "Browser", "delta": 2.0},
        {"process": "Arc", "group": "Browser", "delta": 1.5},
        {"process": "Spotify", "group": "Extras", "delta": 0.5},
        {"process": "idle", "group": "System", "delta": 0.0},  # no traffic -> dropped
    ]
    summary = summarize_by_group(records)
    # Browser is summed (2.0 + 1.5) and lands on top; the idle group is gone.
    assert summary[0] == {"group": "Browser", "mb": 3.5}
    assert {"group": "Extras", "mb": 0.5} in summary
    assert all(row["group"] != "System" for row in summary)


def test_summarize_log_aggregates_and_ranks():
    rows = [
        {"timestamp": "2026-06-01T10:00:00", "process": "Chrome", "group": "Browser", "mb": "2"},
        {"timestamp": "2026-06-01T10:00:10", "process": "Chrome", "group": "Browser", "mb": "3"},
        {"timestamp": "2026-06-01T10:00:10", "process": "Spotify", "group": "Extras", "mb": "1"},
        {"timestamp": "2026-06-01T10:00:20", "process": "", "group": "Extras", "mb": "9"},  # no name
        {"timestamp": "2026-06-01T10:00:20", "process": "Bad", "group": "Extras", "mb": "n/a"},  # unparseable
    ]
    summary = summarize_log(rows, top_n=5)
    assert summary[0] == {"process": "Chrome", "group": "Browser", "mb": 5.0}
    names = [r["process"] for r in summary]
    assert names == ["Chrome", "Spotify"]  # blank + unparseable rows skipped


def test_summarize_log_date_filter_and_topn():
    rows = [
        {"timestamp": "2026-06-01T09:00:00", "process": "A", "group": "X", "mb": "5"},
        {"timestamp": "2026-06-02T09:00:00", "process": "B", "group": "X", "mb": "4"},
        {"timestamp": "2026-06-02T09:30:00", "process": "C", "group": "X", "mb": "1"},
    ]
    only_2nd = summarize_log(rows, top_n=1, on_date="2026-06-02")
    assert only_2nd == [{"process": "B", "group": "X", "mb": 4.0}]
    assert summarize_log([], top_n=5) == []
