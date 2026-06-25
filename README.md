<div align="center">

# 📡 BandwidthBuddy

### Your friendly menu-bar sidekick for catching bandwidth hogs on macOS

*Because your ISP won't tell you which app is quietly eating your Wi-Fi — but BandwidthBuddy will.*

[![Platform: macOS](https://img.shields.io/badge/platform-macOS%2010.15%2B-000000?logo=apple&logoColor=white)](https://www.apple.com/macos/)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Built with rumps](https://img.shields.io/badge/UI-rumps-2ea44f)](https://github.com/jaredks/rumps)
[![Tests: pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Zero telemetry](https://img.shields.io/badge/telemetry-none-brightgreen)](#-privacy)

<br>

<img src="assets/bandwidthbuddy-menu.png" alt="BandwidthBuddy live in the macOS menu bar" width="640">

<sub>Live per-app throughput, right where you can see it — the menu-bar title, the Top 5 Consumers fly-out, and green/red usage bars.</sub>

<br>

**Live demo:** deploying soon

</div>

---

## 🐣 What is this?

BandwidthBuddy lives up in your macOS menu bar and keeps a friendly eye on **which app is using your network, right now.** It reads live per-process traffic straight from macOS's built-in `nettop`, sorts the noisy stuff into readable groups, waves a little red flag when something goes on a bandwidth bender, and lets you **kill the culprit in one click** — no Activity Monitor archaeology required.

It's small, it's honest, and it minds its own business (everything stays on your machine).

## ✨ Features

- **📊 Per-app monitoring** — live network I/O for every process, refreshed automatically.
- **📉 Menu-bar throughput** — the current window's total sits right in the title (`BandwidthBuddy ▾ 8.4 MB`).
- **🚦 At-a-glance usage bars** — green when calm, red when an app is guzzling.
- **🗂 Smart grouping** — processes get filed under *Browser*, *Programming & IDE*, *Extras*, *System*, or *Unknown*.
- **🔔 Threshold alerts** — a macOS notification fires when any app blows past your MB limit.
- **⚙️ Adjustable on the fly** — set that alert threshold from the menu, no restart needed.
- **⏸ Pause / resume** — silence the polling when you don't want it.
- **📝 Usage logging** — every refresh appends a tidy CSV to `~/.bandwidthbuddy/usage.csv` so you can chart your day later.
- **📊 Group totals** — a one-glance "who's using what" roll-up of this window's traffic by category.
- **📈 Today's Top Talkers** — a running leaderboard of the day's heaviest apps, rolled up straight from the usage log.
- **💀 Kill / Super-Kill** — end a misbehaving process, or force-kill it with `sudo` if it's being stubborn.

<div align="center">
<img src="docs/media/menu.png" alt="BandwidthBuddy menu drop-down" width="420">
&nbsp;&nbsp;
<img src="docs/media/actions.png" alt="Per-process Kill / Super Kill actions" width="420">
</div>

## ⚙️ Prerequisites

- **macOS** (Catalina / 10.15 or later — it leans on `nettop`, which ships with the OS)
- **Python 3.8+**

That's genuinely it. `nettop` is already on your Mac.

## 🚀 Quickstart

Copy-paste, top to bottom — no assumed knowledge:

```bash
# 1. Grab the code
git clone https://github.com/waleedsworld/BandwidthBuddy.git
cd BandwidthBuddy

# 2. Make a clean virtual environment (keeps your system Python tidy)
python3 -m venv .venv
source .venv/bin/activate

# 3. Install the one dependency
pip install -r requirements.txt

# 4. Say hello 👋
python -m bandwidthbuddy
```

A new icon pops into your menu bar. Click it to see what's chatting on your network.

> **Prefer double-clicking?** Run `chmod +x run_monitor.command` once, then double-click `run_monitor.command` in Finder.

## 📦 Usage

Click the menu-bar icon to open the drop-down:

- **Top 5 Consumers** — the current heavy hitters, biggest first.
- **Grouped view** — the same processes filed by category.
- Hover any process → **Kill Process** or **Super Kill (sudo)**.
- **⚙︎ Alert Threshold…** — type a new MB limit and hit save.
- **📊 Group Totals (this window)** — this refresh's traffic summed per category.
- **📈 Today's Top Talkers** — the day's biggest consumers so far, from the log.
- **⏸ Pause Monitoring** — take a breather.

## 🎛️ Configuration

BandwidthBuddy reads a handful of environment variables, so you can tune it without touching code:

| Variable | Default | What it does |
|---|---:|---|
| `BB_ALERT_MB` | `4` | MB of new traffic (per refresh) before a notification fires |
| `BB_RED_BAR_MB` | `0.5` | MB that flips a usage bar from green to red |
| `BB_REFRESH_SECONDS` | `10` | How often the numbers refresh |
| `BB_TOP_N` | `5` | How many apps in the "Top consumers" list |
| `BB_LOG` | `1` | Set to `0` to turn off CSV logging |
| `BB_LOG_PATH` | `~/.bandwidthbuddy/usage.csv` | Where the usage log lands |

```bash
# e.g. quieter alerts, snappier refresh:
BB_ALERT_MB=8 BB_REFRESH_SECONDS=5 python -m bandwidthbuddy
```

You can also add your own apps to the group buckets in `bandwidthbuddy/config.py`.

## 🏗️ Architecture

The design rule that keeps this maintainable: **all the real logic lives in `parsing.py`** as plain, dependency-free functions, so it can be unit-tested on any machine. `app.py` is a thin shell that wires those functions into the menu — nothing worth testing hides behind `rumps`.

```mermaid
flowchart LR
    nettop["macOS nettop<br/>(per-process bytes)"] -->|raw text| fetch["app.py · fetch_nettop()"]
    fetch --> parse["parsing.py<br/>parse · diff · group · format"]
    config["config.py<br/>thresholds · groups · env vars"] --> parse
    parse --> menu["rumps menu bar<br/>Top N · groups · usage bars"]
    parse --> alert["threshold alert<br/>(macOS notification)"]
    parse --> log["~/.bandwidthbuddy/usage.csv"]
    menu -->|Kill / Super Kill| kill["subprocess: kill / sudo kill"]
```

### Project layout

```
bandwidthbuddy/
├── __init__.py
├── __main__.py      # so `python -m bandwidthbuddy` just works
├── app.py           # the rumps menu-bar app (the shell)
├── parsing.py       # pure, testable logic — no macOS required
└── config.py        # thresholds, groups, env overrides
tests/
└── test_parsing.py  # unit tests for the parsing layer
run_app.py           # entry point (also used by the .app build)
setup.py             # py2app packaging
```

## 🧪 Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

```
tests/test_parsing.py .......                                   [100%]
7 passed
```

## 🍏 Building a standalone .app

Want a double-clickable app bundle instead of running from source?

```bash
pip install py2app
python setup.py py2app
open "dist/BandwidthBuddy.app"
```

## 🔒 Privacy

Everything happens locally. BandwidthBuddy reads `nettop` on your own machine, keeps its optional CSV log under your home directory, and phones home to exactly nobody — no accounts, no analytics, no network calls of its own.

## 🗺️ Roadmap

- Real per-app throttling (the honest "coming soon" — macOS makes this genuinely hard).
- A little usage-history chart built from the CSV log — the **Today's Top Talkers** digest is the first step. ✅
- A custom menu-bar icon.

## 🤝 Contributing

PRs welcome! Good first issues:

- **Performance** — make the `nettop` parsing even leaner.
- **Features** — a preferences panel, per-IP insight, or that usage chart.
- **Tests** — more coverage around the app shell.

Please keep to PEP 8 and add a test where it makes sense.

## 📄 License

Released under the **MIT License** — see [LICENSE](LICENSE).

---

<div align="center">

*BandwidthBuddy © 2025 Waleed Ajmal — built with 🐍 and a healthy suspicion of Chrome's appetite.*

</div>
