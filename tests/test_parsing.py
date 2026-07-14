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
