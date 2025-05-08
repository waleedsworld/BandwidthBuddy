#!/bin/bash
# Double-click me to launch BandwidthBuddy from source.
# Resolves paths relative to this file, so it works wherever you cloned the repo.
cd "$(dirname "$0")" || exit 1
exec python3 -m bandwidthbuddy
