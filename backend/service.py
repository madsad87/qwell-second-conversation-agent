"""Entry point: python3 backend/service.py [--port 8090]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from qwell_agent.service import Service, serve  # noqa: E402
from qwell_agent.stopgap_data import StopgapData  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8090)
    serve(Service(StopgapData()), ap.parse_args().port)
