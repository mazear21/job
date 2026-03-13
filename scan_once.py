from app.config import load_config
from app.service import run_scan


if __name__ == "__main__":
    cfg = load_config()
    result = run_scan(cfg)
    print(result)
