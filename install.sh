#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
RUNTIME_DIR="$HOME/Library/Application Support/ideck-mac"
LOG_DIR="$HOME/Library/Logs"
PLIST="$HOME/Library/LaunchAgents/local.ai.approval.deck.plist"
PHONEBOX_PFX="$HOME/Library/Application Support/PhoneBox/lan-cert.pfx"
HTTP_PORT="${APPROVAL_DECK_PORT:-8768}"
HTTPS_PORT="${APPROVAL_DECK_HTTPS_PORT:-8769}"

# Dynamically locate Xcode CommandLineTools Python.app binary so macOS Accessibility grant matches Python.app
PY_BIN="$(find /Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions -maxdepth 8 -path "*/Python.app/Contents/MacOS/Python" -type f 2>/dev/null | sort -V | tail -n 1 || true)"
if [ -z "$PY_BIN" ] || [ ! -x "$PY_BIN" ]; then
  PY_BIN="$(command -v python3)"
fi

echo "==> Installing ideck-mac (AI Approval Deck + Mac Trackpad)"
echo "    Source dir  : $SRC_DIR"
echo "    Runtime dir : $RUNTIME_DIR (avoids macOS Desktop/Documents TCC restrictions)"
echo "    Python bin  : $PY_BIN"

# 1. Copy runtime files into ~/Library/Application Support/ideck-mac
mkdir -p "$RUNTIME_DIR" "$LOG_DIR" "$HOME/Library/LaunchAgents"
cp "$SRC_DIR/server.py" "$SRC_DIR/index.html" "$SRC_DIR/trackpad.html" "$RUNTIME_DIR/"
if [ -f "$SRC_DIR/allowlist.json" ] && [ ! -f "$RUNTIME_DIR/allowlist.json" ]; then
  cp "$SRC_DIR/allowlist.json" "$RUNTIME_DIR/allowlist.json"
fi

# 2. Reuse PhoneBox LAN TLS certificate if available so Custom HTML embeds over HTTPS cleanly
if [ -f "$PHONEBOX_PFX" ]; then
  openssl pkcs12 -in "$PHONEBOX_PFX" -passin pass: -nodes -nokeys -out "$RUNTIME_DIR/cert.pem"
  openssl pkcs12 -in "$PHONEBOX_PFX" -passin pass: -nocerts -nodes -out "$RUNTIME_DIR/key.pem"
  chmod 600 "$RUNTIME_DIR/key.pem"
  echo "    TLS cert    : exported from PhoneBox lan-cert.pfx"
else
  echo "    TLS cert    : PhoneBox lan-cert.pfx not found (HTTPS disabled; HTTP still works on :$HTTP_PORT)"
fi

# 3. Register launchd LaunchAgent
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
    <string>$RUNTIME_DIR/server.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/ideck-mac.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/ideck-mac.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)/local.ai.approval.deck" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 1

LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo '127.0.0.1')"

echo ""
echo "==> Done! ideck-mac service is running:"
echo "    Approval Deck (PhoneBox Custom HTML URL): https://$LAN_IP:$HTTPS_PORT/?embed=1"
echo "    Mac Trackpad  (PhoneBox Custom HTML URL): https://$LAN_IP:$HTTPS_PORT/trackpad"
echo "    Standalone HTTP URLs                    : http://$LAN_IP:$HTTP_PORT/  |  /trackpad"
echo ""
echo "Next steps:"
echo "  1. On iPhone/iPad Safari, open https://$LAN_IP:$HTTPS_PORT/ once and trust the local cert."
echo "  2. In macOS System Settings > Privacy & Security > Accessibility (or Device Control), enable Python.app."
