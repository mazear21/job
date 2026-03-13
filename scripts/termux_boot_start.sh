#!/data/data/com.termux/files/usr/bin/bash
set -u

PREFIX=/data/data/com.termux/files/usr
HOME_DIR=/data/data/com.termux/files/home
PROJECT_DIR="$HOME_DIR/erbil_lead_platform"
LOG_DIR="$PROJECT_DIR/logs"
BASH_BIN="$PREFIX/bin/bash"
NOHUP="$PREFIX/bin/nohup"
PKILL="$PREFIX/bin/pkill"
NOTIFY="$PROJECT_DIR/scripts/notify_bot.sh"

mkdir -p "$LOG_DIR"
cd "$PROJECT_DIR" || exit 1
chmod +x "$PROJECT_DIR/scripts/notify_bot.sh" 2>/dev/null || true

if [ -x "$PREFIX/bin/termux-wake-lock" ]; then
	"$PREFIX/bin/termux-wake-lock" || true
fi

# Ensure old processes are cleaned before boot start
"$PKILL" -f "start_platform_24x7.sh" 2>/dev/null
"$PKILL" -f "watchdog.sh" 2>/dev/null
"$PKILL" -f "python run.py" 2>/dev/null
sleep 2

"$NOHUP" "$BASH_BIN" "$PROJECT_DIR/scripts/start_platform_24x7.sh" >> "$LOG_DIR/boot.log" 2>&1 &
"$NOHUP" "$BASH_BIN" "$PROJECT_DIR/scripts/watchdog.sh" >> "$LOG_DIR/boot.log" 2>&1 &

# Public tunnel auto-reconnect
"$NOHUP" "$BASH_BIN" "$PROJECT_DIR/scripts/start_tunnel_24x7.sh" >> "$LOG_DIR/boot.log" 2>&1 &

echo "[$(date '+%F %T')] boot launcher started" >> "$LOG_DIR/boot.log"
"$BASH_BIN" "$NOTIFY" "Lead server booted on phone. Local: http://127.0.0.1:5088" || true
