#!/data/data/com.termux/files/usr/bin/bash
set -u

PREFIX=/data/data/com.termux/files/usr
HOME_DIR=/data/data/com.termux/files/home
PROJECT_DIR="$HOME_DIR/erbil_lead_platform"
LOG_DIR="$PROJECT_DIR/logs"
PYTHON="$PREFIX/bin/python"

mkdir -p "$LOG_DIR"
cd "$PROJECT_DIR" || exit 1

# Prefer venv if it exists on phone
if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
  PYTHON="$PROJECT_DIR/.venv/bin/python"
fi

while true; do
  echo "[$(date '+%F %T')] starting web process" >> "$LOG_DIR/platform.log"
  "$PYTHON" run.py >> "$LOG_DIR/platform.log" 2>&1
  EXIT_CODE=$?
  echo "[$(date '+%F %T')] process exited code=$EXIT_CODE; restarting in 5s" >> "$LOG_DIR/platform.log"
  sleep 5
done
