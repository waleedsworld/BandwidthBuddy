<div align="center">

# 📡 BandwidthBuddy

### Your friendly menu-bar sidekick for catching bandwidth hogs on macOS

*Because your ISP won't tell you which app is quietly eating your Wi-Fi — but BandwidthBuddy will.*

<img src="docs/media/menu.png" alt="BandwidthBuddy live in the macOS menu bar" width="420">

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
- **⚙️ Adjustable on the fly** — set that alert threshold from the menu, no restart needed. *(new)*
- **⏸ Pause / resume** — silence the polling when you don't want it. *(new)*
- **📝 Usage logging** — every refresh appends a tidy CSV to `~/.bandwidthbuddy/usage.csv` so you can chart your day later. *(new)*
- **📊 Group totals** — a one-glance "who's using what" roll-up of this window's traffic by category. *(new)*
- **📈 Today's Top Talkers** — a running leaderboard of the day's heaviest apps, rolled up straight from the usage log. *(new)*
- **💀 Kill / Super-Kill** — end a misbehaving process, or force-kill it with `sudo` if it's being stubborn.

<div align="center">
<img src="docs/media/actions.png" alt="Per-process Kill / Super Kill actions" width="480">
</div>

## ⚙️ Prerequisites

- **macOS** (Catalina or later — it leans on `nettop`, which ships with the OS)
- **Python 3.8+**

That's genuinely it. `nettop` is already on your Mac.

## 🛠️ Installation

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

## 🧰 Project layout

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

The trick that keeps this maintainable: **all the real logic lives in `parsing.py`** as plain functions with no `rumps`/macOS dependency, so it can be unit-tested on any machine. `app.py` is a thin shell that just wires those functions into the menu.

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

## 🌐 Live demo

It's a native macOS menu-bar app, so there's nothing to host on the web — the screenshots above show it in the wild. *(Live demo — deploying soon for the companion usage dashboard.)*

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
