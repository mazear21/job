from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from html import unescape

import feedparser
from dateutil import parser as dt_parser
from telethon import TelegramClient

from app.models import Lead


URGENCY_TERMS = ["urgent", "asap", "immediately", "today", "this week", "عاجل", "زوو", "خێرا"]
BUDGET_TERMS = ["budget", "$", "usd", "iqd", "paid", "freelance", "contract", "مدفوع", "قرارداد"]


def _short(text: str, max_len: int = 280) -> str:
    clean = " ".join(unescape(text or "").split())
    return clean[: max_len - 3] + "..." if len(clean) > max_len else clean


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return dt_parser.parse(value)
    except Exception:
        return None


def _score(lead: Lead, cfg: dict, filters: dict) -> tuple[int, str]:
    text = f"{lead.title} {lead.excerpt} {lead.raw_text}".lower()
    s_cfg = cfg.get("scoring", {})
    reason: list[str] = []
    score = 0

    if any(t.lower() in text for t in filters.get("locations_any", [])):
        score += int(s_cfg.get("location", 25))
        reason.append("location")

    if any(t.lower() in text for t in filters.get("include_terms", [])):
        score += int(s_cfg.get("service_match", 20))
        reason.append("service")

    if any(t in text for t in URGENCY_TERMS):
        score += int(s_cfg.get("urgency", 10))
        reason.append("urgent")

    if any(t in text for t in BUDGET_TERMS):
        score += int(s_cfg.get("budget", 10))
        reason.append("budget")

    src = lead.source.lower()
    if "linkedin" in src:
        score += int(s_cfg.get("source_linkedin", 8))
    elif "telegram" in src:
        score += int(s_cfg.get("source_telegram", 8))
    elif "facebook" in src:
        score += int(s_cfg.get("source_facebook", 6))

    if lead.published_at:
        now = datetime.now(timezone.utc)
        ts = lead.published_at if lead.published_at.tzinfo else lead.published_at.replace(tzinfo=timezone.utc)
        age_h = max((now - ts).total_seconds() / 3600, 0)
        if age_h <= 12:
            score += int(s_cfg.get("fresh_12h", 8))
            reason.append("fresh")
        elif age_h <= 24:
            score += int(s_cfg.get("fresh_24h", 5))
            reason.append("recent")

    return score, ",".join(reason) if reason else "match"


def _passes(lead: Lead, filters: dict) -> bool:
    text = f"{lead.title} {lead.excerpt} {lead.raw_text}".lower()
    locations = [x.lower() for x in filters.get("locations_any", [])]
    includes = [x.lower() for x in filters.get("include_terms", [])]
    excludes = [x.lower() for x in filters.get("exclude_terms", [])]

    if locations and not any(x in text for x in locations):
        return False
    if includes and not any(x in text for x in includes):
        return False
    if excludes and any(x in text for x in excludes):
        return False
    return True


def _is_recent(lead: Lead, cfg: dict) -> bool:
    max_age_days = int(cfg.get("general", {}).get("max_age_days", 7))
    if max_age_days <= 0:
        return True
    if not lead.published_at:
        return False

    now = datetime.now(timezone.utc)
    ts = lead.published_at if lead.published_at.tzinfo else lead.published_at.replace(tzinfo=timezone.utc)
    age_days = (now - ts).total_seconds() / 86400
    return 0 <= age_days <= max_age_days


def fetch_rss(cfg: dict) -> list[Lead]:
    out: list[Lead] = []
    max_items = int(cfg.get("general", {}).get("scan_limit_per_source", 100))
    urls = cfg.get("sources", {}).get("rss", {}).get("urls", [])

    for url in urls:
        parsed = feedparser.parse(url)
        for item in parsed.entries[:max_items]:
            title = (item.get("title") or "").strip()
            link = (item.get("link") or "").strip()
            excerpt = _short(item.get("summary", ""))
            published = item.get("published") or item.get("updated")
            source = "RSS"
            if "linkedin" in link.lower():
                source = "LinkedIn via RSS"
            elif "facebook" in link.lower():
                source = "Facebook via RSS"
            out.append(
                Lead(
                    source=source,
                    title=title,
                    url=link,
                    excerpt=excerpt,
                    published_at=_parse_dt(published),
                    raw_text=f"{title} {excerpt}",
                )
            )
    return out


async def _fetch_telegram_async(cfg: dict) -> list[Lead]:
    tcfg = cfg.get("sources", {}).get("telegram", {})
    api_id = tcfg.get("api_id")
    api_hash = tcfg.get("api_hash")
    phone = tcfg.get("phone")
    channels = tcfg.get("channels", [])
    auto_discover = bool(tcfg.get("auto_discover_joined", True))
    discovery_keywords = [str(x).lower() for x in tcfg.get("discovery_keywords", [])]
    limit = int(tcfg.get("limit_per_channel", 60))

    if not api_id or not api_hash:
        return []

    client = TelegramClient("erbil_lead_platform", api_id, api_hash)
    leads: list[Lead] = []
    await client.connect()
    try:
        if not await client.is_user_authorized():
            return []

        if (not channels) and auto_discover:
            discovered: list[str] = []
            async for dialog in client.iter_dialogs():
                if not dialog.is_channel and not dialog.is_group:
                    continue
                text = f"{dialog.name or ''} {getattr(dialog.entity, 'username', '')}".lower()
                if discovery_keywords and not any(k in text for k in discovery_keywords):
                    continue

                username = getattr(dialog.entity, "username", None)
                if username:
                    discovered.append(f"@{username}")
                else:
                    discovered.append(str(dialog.id))

                if len(discovered) >= 40:
                    break
            channels = discovered

        for channel in channels:
            async for msg in client.iter_messages(channel, limit=limit):
                txt = (msg.message or "").strip()
                if not txt:
                    continue
                c = str(channel).replace("@", "")
                link = ""
                if getattr(msg, "id", None):
                    if c.startswith("-100") or c.startswith("-"):
                        link = ""
                    else:
                        link = f"https://t.me/{c}/{msg.id}"
                leads.append(
                    Lead(
                        source="Telegram",
                        title=_short(txt, 110),
                        url=link,
                        excerpt=_short(txt, 280),
                        published_at=getattr(msg, "date", None),
                        raw_text=txt,
                    )
                )
    finally:
        await client.disconnect()
    return leads


def fetch_telegram(cfg: dict) -> list[Lead]:
    try:
        return asyncio.run(_fetch_telegram_async(cfg))
    except Exception:
        return []


def collect_and_rank(cfg: dict) -> list[Lead]:
    all_items: list[Lead] = []
    if cfg.get("sources", {}).get("rss", {}).get("enabled", False):
        all_items.extend(fetch_rss(cfg))
    if cfg.get("sources", {}).get("telegram", {}).get("enabled", False):
        all_items.extend(fetch_telegram(cfg))

    filters = cfg.get("filters", {})
    ranked: list[Lead] = []
    for lead in all_items:
        if not _is_recent(lead, cfg):
            continue
        if not _passes(lead, filters):
            continue
        lead.priority, lead.reason = _score(lead, cfg, filters)
        ranked.append(lead)

    ranked.sort(key=lambda x: x.priority, reverse=True)
    return ranked
