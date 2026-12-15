"""Entry point: python3 backend/service.py [--port 8090]"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def load_env_local():
    """Read ANTHROPIC_API_KEY etc. from <repo>/.env.local (gitignored). Real environment variables win."""
    path = Path(__file__).resolve().parents[1] / ".env.local"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


load_env_local()

from qwell_agent.data_layer import DataLayer  # noqa: E402
from qwell_agent.service import Service, serve  # noqa: E402
from qwell_agent.stopgap_data import StopgapData  # noqa: E402  (fallback: --stopgap)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--stopgap", action="store_true", help="use the old stopgap adapter instead of the data layer")
    args = ap.parse_args()
    serve(Service(StopgapData() if args.stopgap else DataLayer()), args.port)
