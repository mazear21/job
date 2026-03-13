from __future__ import annotations

import threading
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from app.config import load_config
from app.notifier import send_startup_ping
from app.service import run_scan
from app.storage import init_db, list_leads


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    cfg = load_config()

    db_path = Path(cfg.get("general", {}).get("db_path", "data/leads.db"))
    init_db(db_path)

    def _auto_scan_loop() -> None:
        interval_mins = int(cfg.get("general", {}).get("scan_interval_minutes", 30))
        interval_secs = max(interval_mins, 1) * 60
        while True:
            try:
                run_scan(cfg)
            except Exception:
                pass
            time.sleep(interval_secs)

    if bool(cfg.get("web", {}).get("auto_scan_on_start", True)):
        threading.Thread(target=_auto_scan_loop, daemon=True).start()

    notify_cfg = cfg.get("notify", {})
    if bool(notify_cfg.get("telegram_enabled", False)) and bool(
        notify_cfg.get("startup_ping", True)
    ):
        send_startup_ping(
            bot_token=str(notify_cfg.get("bot_token", "")),
            chat_id=str(notify_cfg.get("chat_id", "")),
            public_url=str(cfg.get("web", {}).get("public_url", "")),
        )

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/leads")
    def api_leads():
        q = request.args.get("q", "")
        min_priority = int(request.args.get("min_priority", 0))
        limit = int(request.args.get("limit", 200))
        max_age_days = int(cfg.get("general", {}).get("max_age_days", 7))
        rows = list_leads(
            db_path,
            limit=limit,
            min_priority=min_priority,
            q=q,
            max_age_days=max_age_days,
        )
        return jsonify({"count": len(rows), "items": rows})

    @app.get("/api/health")
    def api_health():
        return jsonify({"ok": True, "service": "erbil_lead_platform"})

    @app.post("/api/refresh")
    def api_refresh():
        secret = request.headers.get("X-Refresh-Secret", "")
        expected = str(cfg.get("web", {}).get("refresh_secret", ""))
        if not expected or secret != expected:
            return jsonify({"success": False, "message": "Unauthorized"}), 401

        result = run_scan(cfg)
        return jsonify({"success": True, "result": result})

    return app
