from __future__ import annotations

from pathlib import Path

import yaml
from telethon.sync import TelegramClient

BASE_DIR = Path(__file__).resolve().parent
CFG_PATH = BASE_DIR / "config.yaml"
EXAMPLE_PATH = BASE_DIR / "config.example.yaml"


def _load_cfg() -> dict:
    if not CFG_PATH.exists():
        CFG_PATH.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    return yaml.safe_load(CFG_PATH.read_text(encoding="utf-8")) or {}


def _save_cfg(cfg: dict) -> None:
    CFG_PATH.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _pick_channels(client: TelegramClient, keywords: list[str], max_count: int = 25) -> list[str]:
    selected: list[str] = []
    low_keywords = [k.lower() for k in keywords]

    for dialog in client.iter_dialogs():
        if not dialog.is_channel and not dialog.is_group:
            continue

        uname = getattr(dialog.entity, "username", None)
        if not uname:
            continue

        hay = f"{dialog.name or ''} {uname}".lower()
        if low_keywords and not any(k in hay for k in low_keywords):
            continue

        selected.append(f"@{uname}")
        if len(selected) >= max_count:
            break

    return selected


def main() -> None:
    cfg = _load_cfg()
    tg = cfg.setdefault("sources", {}).setdefault("telegram", {})

    print("Telegram onboarding: one-time setup")
    print("You will enter API ID, API HASH, phone, and one OTP code once.")

    api_id_raw = input(f"api_id [{tg.get('api_id', '')}]: ").strip()
    if api_id_raw:
        tg["api_id"] = int(api_id_raw)

    api_hash = input(f"api_hash [{tg.get('api_hash', '')}]: ").strip()
    if api_hash:
        tg["api_hash"] = api_hash

    phone = input(f"phone [{tg.get('phone', '')}]: ").strip()
    if phone:
        tg["phone"] = phone

    keywords = tg.get("discovery_keywords", [])
    kw_raw = input(
        "discovery keywords comma separated (blank to keep current): "
    ).strip()
    if kw_raw:
        keywords = [x.strip() for x in kw_raw.split(",") if x.strip()]
        tg["discovery_keywords"] = keywords

    tg.setdefault("auto_discover_joined", True)
    tg.setdefault("enabled", True)

    if not tg.get("api_id") or not tg.get("api_hash") or not tg.get("phone"):
        raise SystemExit("Missing telegram credentials in config")

    client = TelegramClient("erbil_lead_platform", tg["api_id"], tg["api_hash"])
    client.start(phone=tg["phone"])

    channels = _pick_channels(client, keywords=keywords, max_count=25)
    if channels:
        tg["channels"] = channels
        print(f"Auto-selected {len(channels)} channels/groups")
    else:
        print("No matching public username channels found from your dialogs.")

    _save_cfg(cfg)
    client.disconnect()

    print("Saved config.yaml and Telegram session. Scanner can run automatically now.")


if __name__ == "__main__":
    main()
