Phone 24/7 Deployment (No Laptop Needed)

Goal
- Run the lead platform on phone permanently
- Auto start on reboot
- Auto recover on crashes
- Optional public tunnel reconnect after network changes

Assumptions
- You use Termux + Termux:Boot
- Project path on phone: ~/erbil_lead_platform

1) Copy project to phone
- Place this whole folder in Termux home as ~/erbil_lead_platform

2) Install runtime on phone
- pkg update -y
- pkg install -y python curl openssh termux-api
- cd ~/erbil_lead_platform
- python -m venv .venv
- . .venv/bin/activate
- pip install -r requirements.txt

3) Make scripts executable
- chmod +x ~/erbil_lead_platform/scripts/*.sh

4) Install boot script
- mkdir -p ~/.termux/boot
- cp ~/erbil_lead_platform/scripts/termux_boot_start.sh ~/.termux/boot/start_erbil_platform.sh
- chmod 700 ~/.termux/boot/start_erbil_platform.sh

5) Enable bot notifications
- Edit config.yaml:
  - notify.telegram_enabled: true
  - notify.bot_token: your bot token
  - notify.chat_id: your chat id
  - web.public_url: your LAN IP or tunnel URL

6) Start now without reboot
- bash ~/erbil_lead_platform/scripts/termux_boot_start.sh

7) Check health and logs
- curl http://127.0.0.1:5088/api/health
- tail -f ~/erbil_lead_platform/logs/platform.log
- tail -f ~/erbil_lead_platform/logs/watchdog.log
- tail -f ~/erbil_lead_platform/logs/boot.log

8) Access from phone browser
- http://127.0.0.1:5088

9) Access from same Wi-Fi devices
- http://PHONE_LAN_IP:5088

10) Optional internet access
- Enable tunnel line in scripts/termux_boot_start.sh
- Read URL from logs/tunnel.log

Notes
- If phone reboots, Termux:Boot triggers the service automatically.
- If app crashes, launcher restarts it.
- If health endpoint fails, watchdog restarts launcher.
