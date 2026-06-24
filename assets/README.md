# Demo assets

`bandwidthbuddy-menu.png` shows BandwidthBuddy live in the macOS menu bar: the
menu-bar title reporting the current window throughput (`BandwidthBuddy ▾ 18.0 MB`),
the drop-down actions (Pause Monitoring, Alert Threshold…), and the **Top 5
Consumers** fly-out with per-process usage bars — green when calm, red when an app
is guzzling — exactly as rendered by `bandwidthbuddy/app.py`.

The numbers, ordering, grouping and usage bars in the image are produced by the
project's own `bandwidthbuddy.parsing` / `bandwidthbuddy.config` logic from a
representative `nettop` snapshot, so it mirrors what the app actually draws.
