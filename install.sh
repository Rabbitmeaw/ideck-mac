#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/local.ai.approval.deck.plist"
PHONEBOX_PFX="$HOME/Library/Application Support/PhoneBox/lan-cert.pfx"
HTTP_PORT="${APPROVAL_DECK_PORT:-8768}"
HTTPS_PORT="${APPROVAL_DECK_HTTPS_PORT:-8769}"

# Prefer Xcode CommandLineTools Python.app binary so macOS Accessibility grant matches Python.app
if [ -x "/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python" ]; then
  PY_BIN="/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
else
  PY_BIN="$(command -v python3)"
fi

echo "==> Installing PhoneBox iOS Companion (AI Approval Deck + Mac Trackpad)"
echo "    Project dir : $DIR"
echo "    Python bin  : $PY_BIN"

# 1. Reuse PhoneBox LAN TLS certificate if available so Custom HTML embeds over HTTPS cleanly
if [ -f "$PHONEBOX_PFX" ]; then
  openssl pkcs12 -in "$PHONEBOX_PFX" -passin pass: -nodes -nokeys -out "$DIR/cert.pem"
  openssl pkcs12 -in "$PHONEBOX_PFX" -passin pass: -nocerts -nodes -out "$DIR/key.pem"
  chmod 600 "$DIR/key.pem"
  echo "    TLS cert    : exported from PhoneBox lan-cert.pfx"
else
  echo "    TLS cert    : PhoneBox lan-cert.pfx not found (HTTPS disabled; HTTP still works on :$HTTP_PORT)"
fi

# 2. Register launchd LaunchAgent
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>local.ai.approval.deck</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY_BIN</string>
    <string>$DIR/server.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$DIR/server.log</string>
  <key>StandardErrorPath</key>
  <string>$DIR/server.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)/local.ai.approval.deck" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 1

LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo '127.0.0.1')"

echo ""
echo "==> Done! Service is running:"
echo "    Approval Deck (PhoneBox Custom HTML URL): https://$LAN_IP:$HTTPS_PORT/?embed=1"
echo "    Mac Trackpad  (PhoneBox Custom HTML URL): https://$LAN_IP:$HTTPS_PORT/trackpad"
echo "    Local Hook HTTP endpoint                : http://127.0.0.1:$HTTP_PORT"
echo ""
echo "Next steps:"
echo "  1. On iPhone/iPad Safari, open https://$LAN_IP:$HTTPS_PORT/ once and trust the local cert."
echo "  2. In macOS System Settings > Privacy & Security > Accessibility (or Device Control), enable Python.app."
