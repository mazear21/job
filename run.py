from app.web import create_app
from app.config import load_config


if __name__ == "__main__":
    cfg = load_config()
    host = cfg.get("web", {}).get("host", "0.0.0.0")
    port = int(cfg.get("web", {}).get("port", 5088))
    app = create_app()
    app.run(host=host, port=port, debug=False)
