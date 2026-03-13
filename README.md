Erbil Lead Platform (Isolated from MIS)

This project is fully separated from MIS.
It has its own code, config, dependencies, database, and web dashboard.

Features
- Collects opportunities from RSS and optional Telegram groups/channels
- Supports English, Kurdish, and Arabic keyword matching
- Focuses on Erbil or Kurdistan opportunities for web, systems, and data work
- Ranks opportunities by priority
- Provides a web dashboard with filtering and direct links to posts
- Includes a protected refresh API for live server scanning

Project structure
- app/collectors.py: scans and scores leads
- app/storage.py: SQLite storage and dedupe
- app/service.py: scan pipeline
- app/web.py: Flask APIs and dashboard route
- app/templates/index.html: web UI
- app/static/style.css: UI styling
- scan_once.py: run one scan manually
- run.py: run web server

Setup
1) Create venv and install dependencies
- python -m venv .venv
- .\.venv\Scripts\Activate.ps1
- pip install -r requirements.txt

2) Create config
- copy config.example.yaml config.yaml
- Run one-time onboarding so you do not edit Telegram values manually
- python telegram_onboard.py
- Set web.refresh_secret
- Optional: enable bot alerts in notify section
- Set notify.telegram_enabled=true
- Set notify.bot_token and notify.chat_id
- Set web.public_url to your phone/homelab public dashboard URL

3) Scan once
- python scan_once.py

4) Start web dashboard
- python run.py
- Open http://127.0.0.1:5088

Phone server mode
- Deploy this folder to your phone server
- Run scan_once.py on a schedule (cron/Termux boot script)
- Run run.py to host dashboard
- Call POST /api/refresh with header X-Refresh-Secret to trigger live scan

Security notes
- Keep config.yaml secret
- Do not expose /api/refresh without a strong refresh_secret

Platform notes
- Telegram channel scanning works with Telethon and your Telegram account session
- LinkedIn and Facebook direct scraping is restricted; this project uses RSS discovery paths and should be expanded with approved APIs where available

Telegram scanning info required (one-time)
- api_id and api_hash from my.telegram.org
- phone number linked to Telegram
- one OTP code from Telegram login

After that, the session is saved locally and scanning runs automatically without repeating OTP.

Using your existing Telegram bot
- startup_ping: sends one message when the web service starts
- on_new_only: sends summary only when fresh leads are detected
- keep telegram_enabled=false if you want silent mode
