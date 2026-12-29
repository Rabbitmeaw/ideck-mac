#!/usr/bin/env bash
set -euo pipefail

PLIST="$HOME/Library/LaunchAgents/local.ai.approval.deck.plist"
launchctl bootout "gui/$(id -u)/local.ai.approval.deck" 2>/dev/null || true
rm -f "$PLIST"
echo "Uninstalled local.ai.approval.deck launchd service."
