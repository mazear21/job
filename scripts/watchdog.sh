#!/data/data/com.termux/files/usr/bin/bash
set -u

PREFIX=/data/data/com.termux/files/usr
HOME_DIR=/data/data/com.termux/files/home
PROJECT_DIR="$HOME_DIR/erbil_lead_platform"
LOG_DIR="$PROJECT_DIR/logs"
CURL="$PREFIX/bin/curl"
PKILL="$PREFIX/bin/pkill"
PGREP="$PREFIX/bin/pgrep"
NOHUP="$PREFIX/bin/nohup"
BASH_BIN="$PREFIX/bin/bash"
NOTIFY="$PROJECT_DIR/scripts/notify_bot.sh"
ALERT_TS_FILE="$LOG_DIR/last_alert_ts.txt"

mkdir -p "$LOG_DIR"

while true; do
  if "$CURL" -fsS "http://127.0.0.1:5088/api/health" > /dev/null 2>&1; then
    :
  else
    echo "[$(date '+%F %T')] health check failed, restarting launcher" >> "$LOG_DIR/watchdog.log"
    "$PKILL" -f "start_platform_24x7.sh" 2>/dev/null
    "$PKILL" -f "python run.py" 2>/dev/null
    sleep 2
    cd "$PROJECT_DIR" || exit 1
    "$NOHUP" "$BASH_BIN" "$PROJECT_DIR/scripts/start_platform_24x7.sh" >> "$LOG_DIR/boot.log" 2>&1 &

    NOW_TS=$(date +%s)
    LAST_TS=0
    if [ -f "$ALERT_TS_FILE" ]; then
      LAST_TS=$(cat "$ALERT_TS_FILE" 2>/dev/null || echo 0)
    fi
    if [ $((NOW_TS - LAST_TS)) -ge 600 ]; then
      echo "$NOW_TS" > "$ALERT_TS_FILE"
      "$BASH_BIN" "$NOTIFY" "Lead server health failed. Watchdog restarted service." || true
    fi
  fi

  if ! "$PGREP" -f "start_tunnel_24x7.sh" > /dev/null 2>&1; then
    echo "[$(date '+%F %T')] tunnel process missing, restarting" >> "$LOG_DIR/watchdog.log"
    cd "$PROJECT_DIR" || exit 1
    "$NOHUP" "$BASH_BIN" "$PROJECT_DIR/scripts/start_tunnel_24x7.sh" >> "$LOG_DIR/boot.log" 2>&1 &
    "$BASH_BIN" "$NOTIFY" "Tunnel process missing. Restarted tunnel service." || true
  fi

  sleep 120
done
