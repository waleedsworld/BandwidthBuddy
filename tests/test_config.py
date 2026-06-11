"""Tests for the configuration layer.

The env-var override helpers and the process-grouping table are pure Python
(no rumps / macOS), so they can be exercised on any machine. We reload the
module under a patched environment to confirm the documented overrides
(``BB_ALERT_MB`` etc.) actually take effect.
"""

import importlib

import bandwidthbuddy.config as config


def test_env_float_reads_and_falls_back(monkeypatch):
    monkeypatch.setenv("BB_TEST_FLOAT", "8.5")
    assert config._env_float("BB_TEST_FLOAT", 4.0) == 8.5
    # Missing var -> default.
    monkeypatch.delenv("BB_TEST_FLOAT", raising=False)
    assert config._env_float("BB_TEST_FLOAT", 4.0) == 4.0
    # Garbage value -> default (never raises).
    monkeypatch.setenv("BB_TEST_FLOAT", "not-a-number")
    assert config._env_float("BB_TEST_FLOAT", 4.0) == 4.0


def test_env_int_reads_and_falls_back(monkeypatch):
    monkeypatch.setenv("BB_TEST_INT", "12")
    assert config._env_int("BB_TEST_INT", 5) == 12
    monkeypatch.delenv("BB_TEST_INT", raising=False)
    assert config._env_int("BB_TEST_INT", 5) == 5
    # Floats are not valid ints -> default.
    monkeypatch.setenv("BB_TEST_INT", "3.5")
    assert config._env_int("BB_TEST_INT", 5) == 5


def test_thresholds_pick_up_env_overrides(monkeypatch):
    """Reloading the module with env vars set applies the documented knobs."""
    monkeypatch.setenv("BB_ALERT_MB", "8")
    monkeypatch.setenv("BB_REFRESH_SECONDS", "5")
    monkeypatch.setenv("BB_TOP_N", "3")
    monkeypatch.setenv("BB_RED_BAR_MB", "0.25")
    reloaded = importlib.reload(config)
    try:
        assert reloaded.ALERT_MB_THRESHOLD == 8.0
        assert reloaded.REFRESH_SECONDS == 5
        assert reloaded.TOP_N == 3
        assert reloaded.RED_BAR_THRESHOLD_MB == 0.25
    finally:
        # Restore module defaults for any later tests.
        for name in ("BB_ALERT_MB", "BB_REFRESH_SECONDS", "BB_TOP_N", "BB_RED_BAR_MB"):
            monkeypatch.delenv(name, raising=False)
        importlib.reload(config)


def test_log_enabled_flag_is_truthy_by_default(monkeypatch):
    for falsey in ("0", "false", "no"):
        monkeypatch.setenv("BB_LOG", falsey)
        assert importlib.reload(config).LOG_ENABLED is False
    for truthy in ("1", "yes", "on"):
        monkeypatch.setenv("BB_LOG", truthy)
        assert importlib.reload(config).LOG_ENABLED is True
    monkeypatch.delenv("BB_LOG", raising=False)
    importlib.reload(config)


def test_log_path_expands_user(monkeypatch):
    monkeypatch.setenv("BB_LOG_PATH", "~/some/where/usage.csv")
    reloaded = importlib.reload(config)
    try:
        assert "~" not in reloaded.LOG_PATH
        assert reloaded.LOG_PATH.endswith("some/where/usage.csv")
    finally:
        monkeypatch.delenv("BB_LOG_PATH", raising=False)
        importlib.reload(config)


def test_groups_table_is_wellformed():
    # Every group maps to a non-empty list of substring matchers.
    assert set(config.GROUPS) == {"Browser", "Programming & IDE", "Extras", "System"}
    for name, apps in config.GROUPS.items():
        assert isinstance(apps, list) and apps, name
        assert all(isinstance(a, str) and a for a in apps)
    # The unknown bucket is distinct from every real group.
    assert config.UNKNOWN_GROUP not in config.GROUPS
