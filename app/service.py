from __future__ import annotations

import json
from pathlib import Path

from app.collectors import collect_and_rank
from app.notifier import send_new_leads_summary
from app.storage import init_db, insert_lead_if_new, purge_old_leads


def run_scan(cfg: dict) -> dict:
    db_path = Path(cfg.get("general", {}).get("db_path", "data/leads.db"))
    out_json = Path(cfg.get("general", {}).get("report_json", "data/leads.json"))
    max_age_days = int(cfg.get("general", {}).get("max_age_days", 7))

    init_db(db_path)
    purged = purge_old_leads(db_path, max_age_days=max_age_days)
    ranked = collect_and_rank(cfg)

    new_count = 0
    new_leads = []
    for lead in ranked:
        if insert_lead_if_new(db_path, lead):
            new_count += 1
            new_leads.append(lead)

    payload = [
        {
            "priority": x.priority,
            "reason": x.reason,
            "source": x.source,
            "title": x.title,
            "url": x.url,
            "published_at": x.published_at.isoformat() if x.published_at else None,
            "excerpt": x.excerpt,
        }
        for x in ranked
    ]
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    notify_cfg = cfg.get("notify", {})
    if bool(notify_cfg.get("telegram_enabled", False)):
        on_new_only = bool(notify_cfg.get("on_new_only", True))
        if (not on_new_only) or new_count > 0:
            send_new_leads_summary(
                bot_token=str(notify_cfg.get("bot_token", "")),
                chat_id=str(notify_cfg.get("chat_id", "")),
                leads=new_leads,
                public_url=str(cfg.get("web", {}).get("public_url", "")),
            )

    return {"fetched_ranked": len(ranked), "new_saved": new_count, "old_purged": purged}
