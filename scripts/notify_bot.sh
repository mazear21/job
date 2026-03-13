#!/data/data/com.termux/files/usr/bin/bash
set -u

PREFIX=/data/data/com.termux/files/usr
CURL="$PREFIX/bin/curl"
BOT_TOKEN="8736566654:AAHQQcBYqeAgemTg8IYPtCiRoT4-My6Ccfg"
CHAT_ID="5105107900"

MSG="${1:-}"
if [ -z "$MSG" ]; then
  exit 0
fi

"$CURL" -sS -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
  -H "Content-Type: application/json" \
  -d "{\"chat_id\":\"$CHAT_ID\",\"text\":\"$MSG\",\"disable_web_page_preview\":true}" >/dev/null 2>&1 || true
