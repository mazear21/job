#!/data/data/com.termux/files/usr/bin/bash
set -u

PREFIX=/data/data/com.termux/files/usr
HOME_DIR=/data/data/com.termux/files/home
PROJECT_DIR="$HOME_DIR/erbil_lead_platform"
LOG_DIR="$PROJECT_DIR/logs"
SSH_BIN="$PREFIX/bin/ssh"
CURL="$PREFIX/bin/curl"
LATEST_URL_FILE="$PROJECT_DIR/data/latest_public_url.txt"
NOTIFY="$PROJECT_DIR/scripts/notify_bot.sh"
LAST_URL=""

mkdir -p "$LOG_DIR"

# Optional public tunnel via localhost.run
while true; do
  if ! "$CURL" -fsS "https://google.com" > /dev/null 2>&1; then
    echo "[$(date '+%F %T')] no internet yet, retry in 10s" >> "$LOG_DIR/tunnel.log"
    sleep 10
    continue
  fi

  echo "[$(date '+%F %T')] starting localhost.run tunnel" >> "$LOG_DIR/tunnel.log"
  "$SSH_BIN" -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -R 80:localhost:5088 nokey@localhost.run >> "$LOG_DIR/tunnel.log" 2>&1 &
  TUN_PID=$!
  sleep 8
  URL=$(grep -o "https://[a-z0-9]*\\.lhr\\.life" "$LOG_DIR/tunnel.log" | tail -1)
  if [ -n "$URL" ]; then
    echo "$URL" > "$LATEST_URL_FILE"
    echo "[$(date '+%F %T')] latest public URL: $URL" >> "$LOG_DIR/tunnel.log"
    if [ "$URL" != "$LAST_URL" ]; then
      "$PREFIX/bin/bash" "$NOTIFY" "Lead public URL is live: $URL" || true
      LAST_URL="$URL"
    fi
  fi
  wait "$TUN_PID"
  echo "[$(date '+%F %T')] tunnel disconnected, retry in 8s" >> "$LOG_DIR/tunnel.log"
  "$PREFIX/bin/bash" "$NOTIFY" "Tunnel disconnected. Reconnecting now..." || true
  sleep 8
done
