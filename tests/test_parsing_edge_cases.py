"""Additional edge-case coverage for the pure parsing/formatting layer.

Complements ``test_parsing.py`` by pinning down boundary behaviour (unit
rollover, bar clamping, malformed rows, matcher precedence) so refactors that
subtly change the maths get caught.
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


# -- strip_pid ---------------------------------------------------------------
def test_strip_pid_only_trims_trailing_pid():
    # A dotted name keeps its interior dots; only the trailing .<pid> goes.
    assert strip_pid("com.apple.WebKit.1234") == "com.apple.WebKit"
    assert strip_pid("zoom.us.42") == "zoom.us"
    # Surrounding whitespace is stripped off the final result.
    assert strip_pid("  Slack.900") == "Slack"
    # No trailing digits -> returned as-is (trimmed).
    assert strip_pid("kernel_task") == "kernel_task"


# -- human_readable ----------------------------------------------------------
def test_human_readable_boundaries():
    assert human_readable(0) == "0 B"
    assert human_readable(1023) == "1023 B"
    # Exactly 1024 rolls over to KB.
    assert human_readable(1024) == "1.0 KB"
    assert human_readable(1024 * 1024 - 1) == "1024.0 KB"
    # Huge values never exceed GB (largest configured unit).
    assert human_readable(5 * 1024**3).endswith("GB")
    assert human_readable(2 * 1024**4).endswith("GB")


def test_human_readable_accepts_float_input():
    assert human_readable(1536.0) == "1.5 KB"


# -- bytes_to_mb -------------------------------------------------------------
def test_bytes_to_mb_rounds_to_two_dp():
    assert bytes_to_mb(0) == 0.0
    # 1.5 MB exactly.
    assert bytes_to_mb(1_572_864) == 1.5
    # Rounding to 2 dp.
    assert bytes_to_mb(1_050_000) == round(1_050_000 / 1_048_576, 2)


# -- classify_process --------------------------------------------------------
def test_classify_is_case_insensitive_and_substring():
    assert classify_process("GOOGLE CHROME HELPER", GROUPS) == "Browser"
    assert classify_process("my-Spotify-helper", GROUPS) == "Extras"


def test_classify_respects_group_order_precedence():
    # First matching group (by dict order) wins even if a later group would
    # also match. "Code" (Programming & IDE) is checked before Extras here.
    groups = {"First": ["shared"], "Second": ["shared"]}
    assert classify_process("shared-daemon", groups) == "First"


def test_classify_custom_unknown_label():
    assert classify_process("nothing-here", GROUPS, unknown="???") == "???"


# -- parse_nettop_output -----------------------------------------------------
def test_parse_drops_rows_with_blank_process_name():
    sample = (
        "header,row,here,now,x,y\n"
        "t,.55,,,10,20,0,0\n"          # strips to empty process -> dropped
        "t,RealApp.7,,,10,20,0,0\n"
    )
    records = parse_nettop_output(sample, GROUPS)
    assert [r["process"] for r in records] == ["RealApp"]


def test_parse_handles_empty_byte_fields():
    sample = (
        "header,row,here,now,x,y\n"
        "t,App.1,,,,,0,0\n"            # empty in/out -> treated as 0 -> dropped
        "t,App.2,,,5,,0,0\n"          # 5 in, empty out -> total 5, kept
    )
    records = parse_nettop_output(sample, GROUPS)
    assert len(records) == 1
    assert records[0]["bytes_in"] == 5
    assert records[0]["bytes_out"] == 0
    assert records[0]["total"] == 5


def test_parse_record_shape_is_complete():
    sample = "h,,,,,\nt,Discord.3,,,100,200,0,0\n"
    (record,) = parse_nettop_output(sample, GROUPS)
    assert set(record) == {"process", "bytes_in", "bytes_out", "total", "group"}
    assert record["process"] == "Discord"
    assert record["total"] == 300
    assert record["group"] == "Extras"


def test_parse_none_input_is_safe():
    assert parse_nettop_output(None, GROUPS) == []


# -- usage_bar ---------------------------------------------------------------
def test_usage_bar_clamps_overflow_to_full():
    # Usage above max must not overflow past bar_length.
    bar = usage_bar(100, 10, 0.5, bar_length=10)
    assert len(bar.replace("🟥", "x").replace("🟩", "x").replace("⬜", ".")) == 10
    assert "⬜" not in bar  # fully filled


def test_usage_bar_custom_length():
    assert usage_bar(0, 10, 0.5, bar_length=4) == "⬜" * 4


def test_usage_bar_negative_usage_never_negative_fill():
    bar = usage_bar(-5, 10, 0.5)
    assert bar == "⬜" * 10
