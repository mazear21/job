from __future__ import annotations

from datetime import datetime

import requests


def _post(bot_token: str, chat_id: str, text: str) -> bool:
    if not bot_token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        res = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text[:3900],
                "disable_web_page_preview": True,
            },
            timeout=20,
        )
        return bool(res.ok)
    except Exception:
        return False


def send_startup_ping(bot_token: str, chat_id: str, public_url: str) -> bool:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    text = (
        f"Lead Platform is online ({stamp})\n"
        f"Dashboard: {public_url or 'http://127.0.0.1:5088'}"
    )
    return _post(bot_token, chat_id, text)


def send_new_leads_summary(bot_token: str, chat_id: str, leads: list, public_url: str) -> bool:
    if not leads:
        return False

    lines = [
        f"New leads found: {len(leads)}",
        f"Dashboard: {public_url or 'http://127.0.0.1:5088'}",
        "",
    ]

    for idx, lead in enumerate(leads[:7], start=1):
        lines.append(
            f"{idx}. [{lead.priority}] {lead.title}\n"
            f"Source: {lead.source}\n"
            f"Reason: {lead.reason}\n"
            f"Link: {lead.url or 'N/A'}"
        )
        lines.append("")

    return _post(bot_token, chat_id, "\n".join(lines))
